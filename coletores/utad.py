"""Coletor da plataforma de bolsas de investigação da UTAD (Vila Real)."""

import re
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import (
    PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar, pagina_inesperada)
from coletores.editais import completar

ENDERECO = "https://www.campus.utad.pt/bolsasinvestigacao/lista"
FONTE = "UTAD, bolsas de investigação"
ACEITA_ZERO = True  # conferimos o filtro de áreas antes de aceitar o zero

# "Engenharia - Bolsas de investigação (estudantes...). (BI/UTAD/77/2026)"
TITULO = re.compile(r"(?P<area>.+?) - (?P<tipo>[^(]+?) ?(?:\(.*\))?\.? \((?P<ref>[^()]+/UTAD/[^()]+)\)$")
PERIODO = re.compile(
    r"Período de candidatura: (\d{1,2} de \w+ de \d{4}) a (\d{1,2} de \w+ de \d{4})")


def ler_bolsas(html, hoje):
    pagina = BeautifulSoup(html, "html.parser")
    if "Listagem completa" not in [limpar(o.text) for o in pagina.select("select option")]:
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for anuncio in pagina.select("article.entry-item"):
        link = anuncio.select_one("a.linkLista")
        titulo = TITULO.match(limpar(link.text))
        periodo = PERIODO.search(limpar(anuncio.text))
        if not titulo or not periodo:
            raise ValueError(f"UTAD: anúncio em formato desconhecido: {limpar(link.text)[:80]!r}")
        abertura, prazo = map(ler_data, periodo.groups())
        if not abertura <= hoje <= prazo:
            continue
        projeto = limpar(anuncio.select_one(".projetoUI").text)
        vagas.append({
            "id": "utad-" + link["href"].rstrip("/").split("/")[-1],
            "titulo": f"{titulo['tipo']}: {projeto} (Ref. {titulo['ref']})",
            "instituicao": "Universidade de Trás-os-Montes e Alto Douro",
            "unidade": "",
            "cidade": "Vila Real",
            "vinculo": "bolsa",
            "area": titulo["area"],
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": urljoin(ENDERECO, link["href"]),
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
        return completar(ler_bolsas(resposta.text, hoje), cliente, pausa)
