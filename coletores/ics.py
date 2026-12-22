"""Coletor do Instituto de Ciências Sociais da Universidade de Lisboa.

A página é um texto corrido: títulos em negrito, sem nada no HTML que separe uma vaga
da outra. Lemos as bolsas e os contratos a termo, que não aparecem no portal central.
Os concursos de carreira já vêm por esse portal e pelo Diário da República.
"""

import hashlib
import re
import sys
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import (
    PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar, pagina_inesperada)

ENDERECO = "https://www.ics.ulisboa.pt/info/concursos"
FONTE = "ICS-ULisboa"
ACEITA_ZERO = True  # entre concursos, a página diz que não há processos

PRAZO = re.compile(
    r"(?:prazo de candidaturas? termina|data limite para [^.\d]*?candidaturas?)"
    r"[^.\d]{0,20}(\d{1,2} de [a-zç]+ de \d{4})", re.I)
SEM_VAGAS = re.compile(r"não há (?:processos|concursos)", re.I)
# Depois disto vem o nome de quem coordena, que não guardamos.
COORDENACAO = re.compile(r",? *sob a (?:coordenação|responsabilidade).*")


def ler_seccao(titulo):
    """Diz o vínculo de uma secção, ou None se não nos interessa."""
    titulo = titulo.upper()
    if "BOLSAS DE INVESTIGAÇÃO" in titulo:
        return "bolsa"
    if "A TERMO" in titulo and "TÉCNICO" not in titulo:
        return "contrato"
    return None


def separar_concursos(corpo):
    """Agrupa os parágrafos: [{seccao, vinculo, titulo, textos, link}]."""
    seccao, vinculo, concursos, seccoes = "", None, [], {}
    for bloco in corpo.find_all(recursive=False):
        texto = limpar(bloco.get_text(" "))
        if not texto:
            continue
        negrito = limpar(" ".join(n.get_text(" ") for n in bloco.find_all(["strong", "b"])))
        em_negrito = len(negrito) > 0.9 * len(texto)
        if bloco.name == "h3" or (em_negrito and texto == texto.upper()):
            seccao, vinculo = texto, ler_seccao(texto)
            if vinculo:
                seccoes[seccao] = ""
        elif em_negrito and texto.startswith(("Modelos de", "Formulários")):
            vinculo = None  # acabaram os concursos
        elif vinculo:
            seccoes[seccao] += texto
            if em_negrito and len(texto) > 40 and not SEM_VAGAS.search(texto):
                concursos.append({"seccao": seccao, "vinculo": vinculo, "titulo": texto,
                                  "textos": [], "link": ""})
            elif concursos and concursos[-1]["seccao"] == seccao:
                concursos[-1]["textos"].append(texto)
                link = bloco.select_one("a[href*='/files/']")
                concursos[-1]["link"] = concursos[-1]["link"] or (link["href"] if link else "")
    return concursos, seccoes


def ler_area(titulo, texto):
    area = (re.search(r"Área Científica: ([^.;]+)", texto)
            or re.search(r"\bárea de ([^,(]+)", titulo))
    return limpar(area[1]) if area else "Ciências Sociais"  # a área do instituto


def ler_lista(html, hoje):
    corpo = BeautifulSoup(html, "html.parser").select_one(".field-name-body .field-item")
    concursos, seccoes = separar_concursos(corpo) if corpo else ([], {})
    if not seccoes:
        raise pagina_inesperada(FONTE, html)
    com_concursos = {concurso["seccao"] for concurso in concursos}
    for seccao, texto in seccoes.items():
        if seccao not in com_concursos and not SEM_VAGAS.search(texto):
            print(f"AVISO: {FONTE}: secção sem vagas legíveis: {seccao}", file=sys.stderr)
    vagas = []
    for concurso in concursos:
        titulo, texto = concurso["titulo"], " ".join(concurso["textos"])
        prazos = [ler_data(prazo) for prazo in PRAZO.findall(texto)]
        if not prazos:
            print(f"AVISO: {FONTE}: concurso sem prazo legível: {titulo[:100]}", file=sys.stderr)
            continue
        prazo = max(prazos)  # se foi prolongado, vale o último
        if prazo < hoje:
            continue
        # Há concursos do mesmo projeto com títulos quase iguais: o resumo do título
        # inteiro distingue-os sem criar um id de 600 letras.
        resumo = hashlib.sha256(titulo.encode()).hexdigest()[:10]
        curto = COORDENACAO.sub("", re.sub(r"^\d+\. ", "", titulo)).rstrip(" .")
        vagas.append({
            "id": f"ics-{prazo[:4]}-{resumo}",
            "titulo": curto,
            "instituicao": "Universidade de Lisboa",
            "unidade": "Instituto de Ciências Sociais",
            "cidade": "Lisboa",
            "vinculo": concurso["vinculo"],
            "area": ler_area(titulo, texto),
            "grau_exigido": "desconhecido",
            "data_abertura": "",
            "prazo": prazo,
            "link_oficial": urljoin(ENDERECO, concurso["link"]),
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(ENDERECO)
        resposta.raise_for_status()
        return ler_lista(resposta.text, hoje)
