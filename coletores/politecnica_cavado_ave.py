"""Coletor da Universidade Politécnica do Cávado e do Ave.

O HTML destas páginas tem etiquetas fechadas fora de ordem, e o BeautifulSoup não
consegue saber o que está dentro de quê. Por isso cortamos o texto da página em cada
título de concurso e lemos cada pedaço em separado.
"""

import re
import time
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada

ENDERECO = "https://ipca.pt/procedimentos-concursais/"
LISTAS = {"pessoal-docente-e-investigador": "docência", "pessoal-investigador": "contrato",
          "bolsas-de-investigacao-2024": "bolsa"}  # apesar do nome, tem todos os anos
FONTE = "Universidade Politécnica do Cávado e do Ave"
ACEITA_ZERO = True  # os encerrados continuam na página e servem de conferência

CORTE = re.compile(r"(?=<h3[^>]*accordion-title)")
DIA = r"(\d{1,2})[./](\d{1,2})[./](\d{4})"
# "Candidaturas até 14/01/2027", "Candidaturas: de 23.12.2026 a 07.01.2027"
PRAZO = re.compile(rf"[Cc]andidaturas?:? (?:até |de [\d./]+ a )?{DIA}")
ABERTURA = re.compile(rf"Candidaturas: de {DIA} a ")
PUBLICACAO = re.compile(rf"Publica(?:do em|ção:) {DIA}")
ATO = re.compile(r"\b(Edital|Aviso)[^\d]*?n\.?º ?(\d+(?:-\w)?/\d{4}(?:/2)?)")
CARGO = re.compile(r"((?:Professor|Investigador)(?:/a|\(a\))?(?: [A-Z]\w+)*),? .*?"
                   r"((?:área|grupo) disciplinar .+?)(?:,? d[oa] (?:Departamento|Escola)|$)", re.I)


def ler_dia(partes):
    dia, mes, ano = (int(parte) for parte in partes)
    return date(ano, mes, dia).isoformat()


def ler_concurso(pedaco, vinculo):
    """Devolve (id, título, área, unidade)."""
    nome = limpar(pedaco.h3.text)
    texto = limpar(pedaco.get_text(" "))
    escola = re.search(r"\b(Escola [^-–(]+?) ?(?:[-–(]|$)", nome)
    if vinculo == "bolsa":
        titulo, _, codigo = (limpar(p) for p in nome.partition("Referência:"))
        titulo = re.sub(r"^Atribuição de (?:\w+ \(\d+\) )?", "", titulo).strip(" -–")
        area = re.search(r"Área Científica: ?[–-]? ?(.+?)\.? (?=Unidade de|Projeto:|Edital)", texto)
        chave, area = codigo or nome, area[1] if area else "a confirmar"
    else:
        ato = ATO.search(nome) or ATO.search(texto)
        codigo = f"{ato[1]} n.º {ato[2]}" if ato else ""
        titulo = re.sub(r" ?[-–]? ?(?:Edital|Aviso)[^-–]*?n\.?º.*?(?:-|$) ?", "", nome) or nome
        cargo = CARGO.search(titulo)
        area = re.search(r"áreas? científicas? de (.+?)(?: ou áreas|,? na unidade)", texto)
        area = area[1] if area else "a confirmar"
        if cargo:
            titulo = f"{cargo[1]}, {cargo[2]}"
            area = re.sub(r"^(?:área|grupo) disciplinar (?:de )?", "", cargo[2], flags=re.I)
        chave = codigo or nome
    identificador = re.sub(r"[^a-z0-9]+", "-", chave.lower().replace("n.º", "")).strip("-")
    return (f"upca-{identificador}", f"{titulo} (Ref. {codigo})" if codigo else titulo,
            area, limpar(escola[1]) if escola else "")


def ler_lista(html, lista, hoje):
    vagas, com_prazo = [], 0
    for pedaco in CORTE.split(html)[1:]:
        pedaco = BeautifulSoup(pedaco, "html.parser")
        texto = limpar(pedaco.get_text(" "))
        prazos = [ler_dia(encontrado) for encontrado in PRAZO.findall(texto)]
        if not prazos:
            continue
        com_prazo += 1
        prazo = max(prazos)  # quando é prorrogado, o anúncio fica com os dois
        inicio = ABERTURA.search(texto) or PUBLICACAO.search(texto)
        abertura = ler_dia(inicio.groups()) if inicio else ""
        if prazo < hoje or abertura > hoje:
            continue
        identificador, titulo, area, unidade = ler_concurso(pedaco, LISTAS[lista])
        link = pedaco.select_one("a[href*='/uploads/']")
        vagas.append({
            "id": identificador,
            "titulo": titulo,
            "instituicao": FONTE,
            "unidade": unidade,
            "cidade": "",  # tem polos em Barcelos, Braga, Guimarães e Famalicão
            "vinculo": LISTAS[lista],
            "area": area,
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": urljoin(ENDERECO, link["href"]) if link else ENDERECO + lista + "/",
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    if not com_prazo:
        raise pagina_inesperada(FONTE, html)
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    vagas = {}
    with cliente or criar_cliente() as cliente:
        for lista in LISTAS:
            resposta = cliente.get(ENDERECO + lista + "/")
            resposta.raise_for_status()
            for vaga in ler_lista(resposta.text, lista, hoje):
                vagas.setdefault(vaga["id"], vaga)
            time.sleep(pausa)
    return list(vagas.values())
