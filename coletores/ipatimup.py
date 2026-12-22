"""Coletor do Ipatimup (Porto): bolsas e contratos de investigação.

A página é montada por JavaScript, mas os dados já vêm dentro dela, em JSON. Parte das
vagas do instituto sai no site do i3S, que tem o seu próprio coletor.
"""

import json
import re
import sys
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import (
    DE_INVESTIGACAO, PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada)

ENDERECO = "https://www.ipatimup.pt/emprego"
FONTE = "Ipatimup"
ACEITA_ZERO = True  # a estrutura da página é conferida em cada leitura

BOLSA = re.compile(r"\bbolsas?\b|bolseir|fellowship|research grant", re.I)
TECNICO = re.compile(r"técnic[oa]|administrativ|technician", re.I)


def ler_lista(html, hoje):
    dados = BeautifulSoup(html, "html.parser").select_one("script[data-page]")
    ofertas = json.loads(dados.get_text())["props"].get("jobs") if dados else None
    if ofertas is None:
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for oferta in ofertas:
        titulo = limpar(oferta["title"])
        bolsa = BOLSA.search(titulo)
        if TECNICO.search(titulo) or not (bolsa or DE_INVESTIGACAO.search(titulo)):
            continue
        prazo = (oferta["application_deadline"] or "")[:10]
        if not prazo:
            print(f"AVISO: {FONTE}: vaga sem prazo: {titulo[:100]}", file=sys.stderr)
            continue
        if prazo < hoje:
            continue
        referencia = limpar(oferta["reference"])
        vagas.append({
            "id": f"ipatimup-{oferta['id']}",
            "titulo": f"{titulo} (Ref. {referencia})" if referencia else titulo,
            "instituicao": FONTE,
            "unidade": "",
            "cidade": "Porto",
            "vinculo": "bolsa" if bolsa else "contrato",
            "area": "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": "",
            "prazo": prazo,
            "link_oficial": urljoin(ENDERECO, oferta["url"]),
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
