"""Coletor do GIMM (Lisboa e Oeiras), que juntou o iMM e o Instituto Gulbenkian de Ciência."""

import re
import sys
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import (
    DE_INVESTIGACAO, PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada)
from coletores.editais import completar_areas

ENDERECO = "https://gimm.pt/jobs/?status=open"
FONTE = "GIMM"
ACEITA_ZERO = True  # muitas vagas não têm prazo na lista e ficam de fora

BOLSA = re.compile(r"bolsa|fellowship|research fellow|grant", re.I)
CIDADES = {"Lisbon": "Lisboa", "Oeiras": "Oeiras"}


def ler_lista(html, hoje):
    """Devolve (vagas, quantas de investigação ficaram de fora por não terem prazo)."""
    anuncios = BeautifulSoup(html, "html.parser").select(".media")
    anuncios = [a for a in anuncios if a.select_one("a[href*='/jobs/'] h3")]
    if not anuncios:
        raise pagina_inesperada(FONTE, html)
    vagas, sem_prazo = [], 0
    for anuncio in anuncios:
        titulo = limpar(anuncio.h3.text)
        bolsa = bool(BOLSA.search(titulo))
        if not bolsa and not DE_INVESTIGACAO.search(titulo):
            continue
        prazo = re.search(r"closes at (\d{2})/(\d{2})/(\d{4})", limpar(anuncio.get_text(" ")))
        if not prazo:
            sem_prazo += 1
            continue
        prazo = "-".join(reversed(prazo.groups()))
        if prazo < hoje:
            continue
        link = anuncio.select_one("a[href*='/jobs/']")["href"]
        nome = link.strip("/").split("/")[-1]
        vagas.append({
            # O nome no endereço pode ser reutilizado; o prazo distingue.
            "id": f"gimm-{nome}-{prazo}",
            "titulo": titulo,
            "instituicao": FONTE,
            "unidade": "",
            "cidade": CIDADES.get(limpar(anuncio.select_one("p").text), ""),
            "vinculo": "bolsa" if bolsa else "contrato",
            "area": "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": "",
            "prazo": prazo,
            "link_oficial": link,
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas, sem_prazo


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(ENDERECO)
        resposta.raise_for_status()
        vagas, sem_prazo = ler_lista(resposta.text, hoje)
        completar_areas(vagas, cliente, pausa)
    if sem_prazo:
        print(f"{FONTE}: {sem_prazo} vagas sem prazo na lista ficaram de fora", file=sys.stderr)
    return vagas
