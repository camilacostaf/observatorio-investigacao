"""Coletor da Universidade Politécnica da Guarda.

É o mesmo sistema de Leiria, mas com uma lista só para docentes, bolsas e técnicos.
"""

import re
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada
from coletores.leiria import SEM_CONCURSOS, baixar_paginas, ler_dia

ENDERECO = "https://recrutamento.politecnicoguarda.pt/processos-ativos"
FONTE = "Universidade Politécnica da Guarda"
ACEITA_ZERO = True  # sem concursos, a página diz isso por escrito

# O "Título de Especialista" é um título académico, não uma vaga.
FORA = re.compile(r"técnic[oa]|assistente operacional|dirigente|direção|chefe|mobilidade"
                  r"|título de especialista|para o cargo", re.I)
# Uma "bolsa de recrutamento" é uma lista de candidatos a docente, não uma bolsa.
VINCULOS = [("bolsa", r"bolsa(?! de (?:recrutamento|interessados))"),
            ("docência", r"professor|docente|assistente convidad"),
            ("contrato", r"investigador|doutorad")]


def ler_lista(html, hoje, instituicao=FONTE, fonte=FONTE, endereco=ENDERECO,
              prefixo="upg"):
    links = BeautifulSoup(html, "html.parser").select("a[href*='recruitment_process_id=']")
    if not links and SEM_CONCURSOS not in html:
        raise pagina_inesperada(fonte, html)
    vagas = {}
    for link in links:
        anuncio = link  # as datas podem estar dentro do link ou ao lado dele
        while anuncio and not anuncio.select_one(".application_end_date"):
            anuncio = anuncio.parent
        if not anuncio or len(anuncio.select(".application_end_date")) != 1:
            raise pagina_inesperada(fonte, html)
        abertura = ler_dia(anuncio, "application_begin_date")
        prazo = ler_dia(anuncio, "application_end_date")
        titulo = limpar(anuncio.select_one("h3").text)
        if FORA.search(titulo) or not abertura <= hoje <= prazo:
            continue
        numero = re.search(r"recruitment_process_id=(\d+)", link["href"])[1]
        codigo = re.match(r"(PC\w+[-_]\d{4})\s*[-_–]\s*(.+)", titulo)
        vagas[numero] = {
            "id": f"{prefixo}-{numero}",
            "titulo": f"{codigo[2]} (Ref. {codigo[1]})" if codigo else titulo,
            "instituicao": instituicao,
            "unidade": "",
            "cidade": "",  # têm escolas em mais de uma cidade
            "vinculo": next((v for v, padrao in VINCULOS if re.search(padrao, titulo, re.I)),
                            "a confirmar"),
            "area": "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": urljoin(endereco, link["href"]),
            "fonte": fonte,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        }
    return list(vagas.values())


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        return [vaga for html in baixar_paginas(cliente, ENDERECO, pausa)
                for vaga in ler_lista(html, hoje)]
