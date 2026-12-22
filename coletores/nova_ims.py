"""Coletor da NOVA IMS (Lisboa): docentes e investigadores.

A página "Bolsa de Emprego" mistura docentes e técnicos e não mostra prazos. Cada
docente tem o edital do Diário da República em PDF, que diz "30 dias úteis a contar da
publicação". O prazo é calculado a partir daí, como em Évora.
"""

import re
import sys
import time
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import (
    DE_INVESTIGACAO, PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada)
from coletores.editais import achar_dias_uteis, achar_publicacao, ler_pdf, somar_dias_uteis

ENDERECO = "https://novaims.unl.pt/pt/quem-somos/bolsa-de-emprego/"
FONTE = "NOVA IMS"
ACEITA_ZERO = True  # há épocas só com vagas técnicas

FUNCAO = re.compile(r"^Função a desempenhar: ?(.+)", re.I)
ATO = re.compile(r"\b(Edital|Aviso)\D*(\d+)/(\d{4})", re.I)
DOCENTE = re.compile(r"professor|docente|leitor", re.I)
BOLSA = re.compile(r"\bbolsas? de|bolseir", re.I)


def ler_lista(html):
    """Devolve (função, vínculo, referência, link) das vagas que nos interessam."""
    ofertas, funcoes, funcao = [], 0, ""
    # As listas da página estão encaixadas de formas diferentes. A ordem é que não muda:
    # primeiro a função, e depois o ficheiro da mesma oferta.
    for item in BeautifulSoup(html, "html.parser").select(".content__copy li"):
        if item.select_one("li"):
            continue
        texto = limpar(item.get_text(" "))
        encontrada = FUNCAO.search(texto)
        if encontrada:
            funcao, funcoes = encontrada[1], funcoes + 1
            continue
        link = item.select_one("a[href*='/media/']")
        if not link or not funcao:
            continue
        vinculo = ("docência" if DOCENTE.search(funcao) else "bolsa" if BOLSA.search(funcao)
                   else "contrato" if DE_INVESTIGACAO.search(funcao) else None)
        ato = ATO.search(limpar(link.get_text(" ")))
        if vinculo and ato:
            referencia = f"{ato[1].capitalize()} n.º {ato[2]}/{ato[3]}"
            ofertas.append((funcao, vinculo, referencia, urljoin(ENDERECO, link["href"])))
        elif vinculo:
            # Ainda não vimos nenhuma assim. O aviso evita que se perca em silêncio.
            print(f"AVISO: {FONTE}: vaga sem edital do Diário: {funcao[:100]}", file=sys.stderr)
        funcao = ""  # os outros ficheiros da oferta são atas e listas
    if not funcoes:
        raise pagina_inesperada(FONTE, html)
    return ofertas


def montar_vaga(oferta, texto, hoje):
    """Devolve None se o prazo não se puder calcular ou se já tiver passado."""
    funcao, vinculo, referencia, link = oferta
    abertura, dias = achar_publicacao(texto), achar_dias_uteis(texto)
    if not abertura or not dias:
        print(f"AVISO: {FONTE}: edital sem prazo legível: {referencia}", file=sys.stderr)
        return None
    prazo = somar_dias_uteis(abertura, dias)
    if not abertura <= hoje <= prazo:
        return None
    return {
        "id": "novaims-" + re.sub(r"[^a-z0-9]+", "-", referencia.lower().replace("n.º ", "")),
        "titulo": f"{funcao} (Ref. {referencia})",
        "instituicao": "Universidade NOVA de Lisboa",
        "unidade": "NOVA Information Management School (NOVA IMS)",
        "cidade": "Lisboa",
        "vinculo": vinculo,
        "area": "a confirmar",  # a função já diz a área disciplinar
        "grau_exigido": "desconhecido",
        "data_abertura": abertura,
        "prazo": prazo,
        "link_oficial": link,
        "fonte": FONTE,
        "primeira_vez_visto": hoje,
        "ultima_vez_visto": hoje,
    }


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    vagas = []
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(ENDERECO)
        resposta.raise_for_status()
        for oferta in ler_lista(resposta.text):
            time.sleep(pausa)
            edital = cliente.get(oferta[3])
            edital.raise_for_status()
            vaga = montar_vaga(oferta, ler_pdf(edital.content), hoje)
            if vaga:
                vagas.append(vaga)
    return vagas
