"""Coletor das bolsas da NOVA FCSH (Faculdade de Ciências Sociais e Humanas).

A página reúne as bolsas dos centros da faculdade: CICS.NOVA, IPRI, CESEM, IEM e outros.
Os investigadores ficam de fora: a lista não mostra prazos, e os avisos já vêm do Diário.
"""

import re
import sys
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar, pagina_inesperada
from limpeza import simplificar

ENDERECO = "https://www.fcsh.unl.pt/faculdade/concursos_para_bolseiros/"
FONTE = "NOVA FCSH (bolsas)"
FACULDADE = "Faculdade de Ciências Sociais e Humanas"
ACEITA_ZERO = True  # sem concursos, fica só o texto de apresentação

BOLSA = re.compile(r"^(?:\d+ )?bolsas? de ", re.I)  # a versão inglesa repete a mesma vaga
PRAZO = re.compile(r"Data limite: ?(\d{1,2} (?:de )?[a-zç]+ (?:de )?\d{4})", re.I)
AREA = re.compile(r"Áreas? científicas?: ?(.+?) [–-] ", re.I)
# O IHC tem site próprio, que já é uma fonte (ihc.py). Sem isto, contaria duas vezes.
JA_COBERTOS = {"IHC", "Instituto de História Contemporânea"}


def ler_lista(html, hoje):
    pagina = BeautifulSoup(html, "html.parser")
    if "concursos para bolseiros" not in limpar(pagina.get_text(" ")):
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for link in pagina.select("a[href*='/documentos/concursos/']"):
        anuncio = limpar(link.text)
        if not BOLSA.search(anuncio):
            continue
        prazo = PRAZO.search(anuncio)
        if not prazo:
            print(f"AVISO: {FONTE}: bolsa sem prazo legível: {anuncio[:100]}", file=sys.stderr)
            continue
        prazo = ler_data(prazo[1])
        # "1 Bolsa de Investigação (BI) para licenciado – IPRI – Área científica: ..."
        partes = re.split(r" [–-] ", anuncio)
        centro = partes[1] if len(partes) > 1 and ":" not in partes[1] else ""
        if prazo < hoje or centro in JA_COBERTOS:
            continue
        area = AREA.search(anuncio)
        titulo = re.sub(r"^\d+ ", "", partes[0])
        arquivo = link["href"].rsplit("/", 1)[1].removesuffix(".pdf")
        vagas.append({
            "id": "fcsh-" + re.sub(r"[^a-z0-9]+", "-", simplificar(arquivo)).strip("-"),
            "titulo": f"{titulo}, {centro}" if centro else titulo,
            "instituicao": "Universidade NOVA de Lisboa",
            "unidade": f"{FACULDADE}, {centro}" if centro else FACULDADE,
            "cidade": "Lisboa",
            "vinculo": "bolsa",
            "area": area[1] if area else "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": "",
            "prazo": prazo,
            "link_oficial": link["href"],
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(ENDERECO)  # uma página só, por isso não há pausa a cumprir
        resposta.raise_for_status()
        return ler_lista(resposta.text, hoje)
