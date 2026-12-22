"""Coletor do Instituto Nacional de Saúde Doutor Ricardo Jorge: bolsas e investigadores."""

import re
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import (
    DE_INVESTIGACAO, PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada)

ENDERECO = ("https://www.insa.min-saude.pt/category/institucional/"
            "instrumentos-de-gestao/recrutamento/")
FONTE = "Instituto Nacional de Saúde Doutor Ricardo Jorge"
ACEITA_ZERO = True  # os encerrados continuam na página e servem de conferência

DIA = r"(\d{2})/(\d{2})/(\d{4})"
PRAZO = re.compile(rf"Prazo de candidatura: ?{DIA} a {DIA}")


def ler_lista(html, hoje):
    vagas, com_prazo = [], 0
    for anuncio in BeautifulSoup(html, "html.parser").select("li"):
        texto = limpar(anuncio.get_text(" "))
        prazo = PRAZO.search(texto)
        if not prazo or anuncio.select_one("li"):
            continue
        com_prazo += 1
        abertura = "-".join(prazo.groups()[2::-1])
        prazo = "-".join(prazo.groups()[:2:-1])
        texto = texto.split(" Prazo de candidatura")[0]
        bolsa = texto.startswith("Bolsa")
        if not abertura <= hoje <= prazo or texto.startswith("Oferta de mobilidade"):
            continue
        if not bolsa and not DE_INVESTIGACAO.search(texto):
            continue
        # As áreas aceites vêm no fim, entre parênteses.
        area = re.search(r" \(([^()]+)\)\.?$", texto)
        titulo = texto[:area.start()] if area else texto
        titulo = re.sub(r" – \d+ vagas? – a candidatos \(M/F\)", "", titulo)
        # "Aviso n.º 19897/2026/2, de 12 de agosto – ...": o número liga ao Diário
        aviso = re.match(r"(Aviso|Edital)[^\d]*([\w-]+/\d{4}(?:/2)?).*? – (.+)", titulo)
        if aviso:
            titulo = f"{aviso[3]} (Ref. {aviso[1]} {aviso[2]})"
        link = anuncio.select_one("a[href]")
        arquivo = link["href"].rsplit("/", 1)[1].rsplit(".", 1)[0] if link else titulo[:60]
        vagas.append({
            "id": "insa-" + re.sub(r"[^a-z0-9]+", "-", arquivo.lower()).strip("-") + f"-{prazo}",
            "titulo": titulo,
            "instituicao": FONTE,
            "unidade": "",
            "cidade": "",  # tem polos em Lisboa, no Porto e em Águas de Moura
            "vinculo": "bolsa" if bolsa else "contrato",
            "area": area[1] if area else "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": link["href"] if link else ENDERECO,
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    if not com_prazo:
        raise pagina_inesperada(FONTE, html)
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(ENDERECO)
        resposta.raise_for_status()
        return ler_lista(resposta.text, hoje)
