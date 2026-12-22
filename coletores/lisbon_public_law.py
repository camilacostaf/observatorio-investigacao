"""Coletor do Lisbon Public Law, centro da Faculdade de Direito da Universidade de Lisboa."""

import re
import sys
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import (
    DE_INVESTIGACAO, PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar, pagina_inesperada)

ENDERECO = "https://lisbonpubliclaw.pt/open-calls/"
FONTE = "Lisbon Public Law"
ACEITA_ZERO = True  # as chamadas fechadas continuam na página e servem de conferência

# A categoria do site não chega: em "Bolsas de Investigação" já apareceu uma lista de
# consultores para chamar quando houver trabalho. Por isso olhamos também o título.
BOLSA = re.compile(r"bolsas? de (?:iniciação à |pós-?doutoramento|doutoramento|investigação)", re.I)
PRAZO = re.compile(r"Data limite: (\d{1,2} \w+ \d{4})", re.I)


def ler_lista(html, hoje):
    cartoes = BeautifulSoup(html, "html.parser").select(".jet-listing-grid__item[data-post-id]")
    if not cartoes or not any(PRAZO.search(limpar(c.get_text(" "))) for c in cartoes):
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for cartao in cartoes:
        titulo = limpar(cartao.h5.text) if cartao.h5 else ""
        categoria = limpar(cartao.h2.text) if cartao.h2 else ""
        if categoria == "Bolsas de Investigação" and BOLSA.search(titulo):
            vinculo = "bolsa"
        elif categoria == "Contratação" and DE_INVESTIGACAO.search(titulo):
            vinculo = "contrato"
        else:
            continue
        prazo = PRAZO.search(limpar(cartao.get_text(" ")))
        if not prazo:
            print(f"AVISO: {FONTE}: vaga sem prazo legível: {titulo[:100]}", file=sys.stderr)
            continue
        prazo = ler_data(prazo[1])
        if prazo < hoje:
            continue
        vagas.append({
            "id": f"lpl-{cartao['data-post-id']}",
            "titulo": titulo.removeprefix("Open Call | "),
            "instituicao": "Universidade de Lisboa",
            "unidade": "Faculdade de Direito, Lisbon Public Law",
            "cidade": "Lisboa",
            "vinculo": vinculo,
            "area": "Direito",  # é um centro de uma só disciplina
            "grau_exigido": "desconhecido",
            "data_abertura": "",
            "prazo": prazo,
            "link_oficial": cartao.select_one("a[href]")["href"],
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(ENDERECO)  # as mais novas vêm primeiro
        resposta.raise_for_status()
        return ler_lista(resposta.text, hoje)
