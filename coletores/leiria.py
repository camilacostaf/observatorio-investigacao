"""Coletor da Universidade de Leiria e Oeste (antigo Politécnico de Leiria)."""

import re
import time
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada
from coletores.editais import completar_areas

ENDERECO = "https://recrutamento.ipleiria.pt/processos-ativos/"
LISTAS = {"bolseiros": "bolsa", "docentes": "docência", "investigadores": "contrato"}
FONTE = "Universidade de Leiria e Oeste"
ACEITA_ZERO = True  # sem concursos, a página diz isso por escrito
MAXIMO_DE_PAGINAS = 20  # evita um ciclo sem fim se o site mudar
SEM_CONCURSOS = "Não existem procedimentos concursais ativos"


def ler_dia(anuncio, campo):
    caixa = anuncio.select_one(f".{campo}")
    return "-".join(limpar(caixa.select_one(f".{parte}").text) for parte in ("ano", "mes", "dia"))


def baixar_paginas(cliente, endereco, pausa):
    """O sistema mostra cinco concursos por página e liga às outras por número."""
    paginas = []
    numero = ultima = 1
    while numero <= min(ultima, MAXIMO_DE_PAGINAS):
        # O nome do parâmetro muda de site para site: usamos o que a página traz.
        endereco_da_vez = endereco if numero == 1 else f"{endereco}?{parametro}={numero}"
        resposta = cliente.get(endereco_da_vez)
        resposta.raise_for_status()
        time.sleep(pausa)
        paginas.append(resposta.text)
        for parametro, outra in re.findall(r"[?&;](recruitment_processes_list\w*_page)=(\d+)",
                                           resposta.text):
            ultima = max(ultima, int(outra))
        numero += 1
    return paginas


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
            for html in baixar_paginas(cliente, ENDERECO + lista, pausa):
                for vaga in ler_lista(html, lista, hoje):
                    # Uma bolsa de pós-doutoramento sai também em "investigadores".
                    # A lista de bolseiros vem primeiro, e é ela que vale.
                    vagas.setdefault(vaga["id"], vaga)
        bolsas = [vaga for vaga in vagas.values() if vaga["vinculo"] == "bolsa"]
        completar_areas(bolsas, cliente, pausa, abrir_edital=True)
    return list(vagas.values())
