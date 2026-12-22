"""Coletor da Universidade de Leiria e Oeste (antigo Politécnico de Leiria)."""

import re
import time
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada

ENDERECO = "https://recrutamento.ipleiria.pt/processos-ativos/"
LISTAS = {"bolseiros": "bolsa", "docentes": "docência", "investigadores": "contrato"}
FONTE = "Universidade de Leiria e Oeste"
ACEITA_ZERO = True  # sem concursos, a página diz isso por escrito
SEM_CONCURSOS = "Não existem procedimentos concursais ativos"


def ler_dia(anuncio, campo):
    caixa = anuncio.select_one(f".{campo}")
    return "-".join(limpar(caixa.select_one(f".{parte}").text) for parte in ("ano", "mes", "dia"))


def ler_lista(html, lista, hoje):
    anuncios = BeautifulSoup(html, "html.parser").select("a[href*='recruitment_process_id=']")
    if not anuncios and SEM_CONCURSOS not in html:
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for anuncio in anuncios:
        abertura = ler_dia(anuncio, "application_begin_date")
        prazo = ler_dia(anuncio, "application_end_date")
        if not abertura <= hoje <= prazo:
            continue
        numero = re.search(r"recruitment_process_id=(\d+)", anuncio["href"]).group(1)
        vagas.append({
            "id": f"leiria-{numero}",
            "titulo": limpar(anuncio.select_one("h3").text),
            "instituicao": "Universidade de Leiria e Oeste",
            "unidade": "",
            "cidade": "",  # tem escolas em Leiria, Peniche e Caldas da Rainha
            "vinculo": LISTAS[lista],
            "area": "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": urljoin(ENDERECO, anuncio["href"]),
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    vagas = {}
    with cliente or criar_cliente() as cliente:
        for lista in LISTAS:
            resposta = cliente.get(ENDERECO + lista)
            resposta.raise_for_status()
            for vaga in ler_lista(resposta.text, lista, hoje):
                # Uma bolsa de pós-doutoramento sai também em "investigadores".
                # A lista de bolseiros vem primeiro, e é ela que vale.
                vagas.setdefault(vaga["id"], vaga)
            time.sleep(pausa)
    return list(vagas.values())
