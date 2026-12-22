"""Coletor do Instituto Superior de Engenharia do Porto (ISEP): só bolsas."""

import re
import sys
from datetime import date
from urllib.parse import unquote, urljoin

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar, pagina_inesperada
from coletores.editais import completar_areas
from limpeza import simplificar

# É uma notícia que o ISEP atualiza sempre que abre ou encerra uma bolsa.
ENDERECO = "https://www.isep.ipp.pt/New/ViewNew/5672"
FONTE = "ISEP (bolsas)"
ACEITA_ZERO = True  # entre concursos a lista pode ficar vazia

PRAZO = re.compile(r" *[-–] *candidaturas até (\d{1,2}) de ([a-zç]+)(?: (?:de )?(\d{4}))?", re.I)


def ler_prazo(dia, mes, ano, hoje):
    """Muitos prazos não têm ano. Vale o ano que deixa a data mais perto de hoje.

    Assim "30 de junho", visto em dezembro, é o junho que passou, e não o próximo.
    """
    if ano:
        return ler_data(f"{dia} {mes} {ano}")
    este = date.fromisoformat(hoje)
    datas = [ler_data(f"{dia} {mes} {este.year + n}") for n in (-1, 0, 1)]
    return min(datas, key=lambda d: abs(date.fromisoformat(d) - este))


def ler_lista(html, hoje):
    pagina = BeautifulSoup(html, "html.parser")
    titulo = pagina.select_one('meta[property="og:title"]')
    corpo = pagina.select_one(".content-text-body")
    if corpo is None or "bolsas de investiga" not in (titulo or {}).get("content", "").lower():
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for link in corpo.select("a[href]"):
        anuncio = limpar(link.text)
        if "bolsa" not in anuncio.lower():
            continue
        prazo = PRAZO.search(anuncio)
        if not prazo:
            print(f"AVISO: {FONTE}: bolsa sem prazo legível: {anuncio[:100]}", file=sys.stderr)
            continue
        dia = ler_prazo(*prazo.groups(), hoje)
        if dia < hoje:
            continue
        nome = re.sub(r"^\d+ ", "", anuncio[:prazo.start()])
        # O "(1)" no fim do arquivo é só uma nova versão do mesmo edital.
        arquivo = unquote(link["href"]).rsplit("/", 1)[-1].removesuffix(".pdf")
        arquivo = re.sub(r"\(\d+\)$", "", arquivo)
        vagas.append({
            "id": "isep-" + re.sub(r"[^a-z0-9]+", "-", simplificar(arquivo)).strip("-"),
            "titulo": re.sub(r" +- +Projeto ", ", projeto ", nome),
            "instituicao": "Universidade Técnica do Porto",
            "unidade": "Instituto Superior de Engenharia do Porto",
            "cidade": "Porto",
            "vinculo": "bolsa",
            "area": "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": "",
            "prazo": dia,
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
        return completar_areas(ler_lista(resposta.text, hoje), cliente, pausa)
