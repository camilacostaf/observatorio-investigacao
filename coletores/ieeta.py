"""Coletor do IEETA, centro da Universidade de Aveiro: só bolsas."""

import re
from datetime import date, datetime

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada

ENDERECO = "https://www.ieeta.pt/join-us/"
FONTE = "IEETA (Universidade de Aveiro)"
ACEITA_ZERO = True  # as encerradas continuam na página e servem de conferência
# A área vem abreviada na referência: Ref40/2026/BI/EngªInf./IEETA
AREAS = {"Inf.": "Informática", "EngªInf.": "Engenharia Informática"}


def ler_lista(html, hoje):
    anuncios = BeautifulSoup(html, "html.parser").select("article.ieeta-jobcard")
    if not anuncios:
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for anuncio in anuncios:
        # O mês vem em inglês: "December 23, 2026"
        prazo = re.search(r"Deadline:\s*(\w+ \d+, \d{4})", anuncio.get_text(" "))
        if not prazo:
            raise pagina_inesperada(FONTE, html)
        prazo = datetime.strptime(prazo[1], "%B %d, %Y").date().isoformat()
        if prazo < hoje:
            continue
        titulo = limpar(anuncio.h2.text)
        referencia = limpar(anuncio.select_one(".ieeta-jobcard__ref").text)
        numero, ano, _, area = re.search(
            r"Ref\s*(\d+)/(\d{4})/([^/]+)/([^/]+)", referencia).groups()
        em_ingles = re.search(r" in (.+?) – ", titulo)
        link = anuncio.select_one("a[href]")
        vagas.append({
            "id": f"ieeta-{ano}-{numero}",
            "titulo": titulo,
            "instituicao": "Universidade de Aveiro",
            "unidade": "IEETA",
            "cidade": "Aveiro",
            "vinculo": "bolsa",
            "area": em_ingles[1] if em_ingles else AREAS.get(area, "a confirmar"),
            "grau_exigido": "desconhecido",
            "data_abertura": "",
            "prazo": prazo,
            "link_oficial": link["href"] if link else ENDERECO,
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
