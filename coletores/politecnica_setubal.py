"""Coletor da Universidade Politécnica de Setúbal.

Quando foi escrito, em 22/12/2026, a página só tinha uma vaga técnica. Por isso ele é
desconfiado: se uma vaga vier num formato que não conhecemos, interrompe e avisa.
"""

import re
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import (
    PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar, pagina_inesperada)

ENDERECO = ("https://www.unips.pt/conhecer/organizacao/gestao-pessoas/recrutamento/"
            "candidaturas-abertas/")
FONTE = "Universidade Politécnica de Setúbal"
ACEITA_ZERO = True  # é normal não haver vagas de docência ou investigação
VINCULOS = {"docente": "docência", "investigador": "contrato", "bolseir": "bolsa",
            "bolsa": "bolsa"}


def ler_pagina(html, hoje):
    pagina = BeautifulSoup(html, "html.parser")
    if "CANDIDATURAS ABERTAS" not in limpar(pagina.get_text(" ")).upper():
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for marca in pagina.find_all(string=re.compile(r"^\s*Candidaturas:")):
        cartao = marca.find_parent(class_="elementor-container")
        partes = [limpar(p.text) for p in cartao.select("p, h2, h3")] if cartao else []
        partes = [p for p in partes if p]
        texto = limpar(cartao.get_text(" ")) if cartao else ""
        categoria = partes[0].lower() if partes else ""
        if categoria.startswith("pessoal técnico"):
            continue
        vinculo = next((v for chave, v in VINCULOS.items() if chave in categoria), None)
        prazo = re.search(r"Candidaturas: ?Até (\d{1,2} de \w+ de \d{4})", texto, re.I)
        if not vinculo or not prazo or len(partes) < 4:
            raise pagina_inesperada(FONTE, html)
        prazo = ler_data(prazo[1])
        if prazo < hoje:
            continue
        link = cartao.select_one("a[href]")
        codigo = re.search(r"OE\d{6}/\d{4}", texto)
        titulo = f"{partes[1]}, {partes[2]}"
        publicado = re.search(r"Publicado a (\d{1,2} de \w+ de \d{4})", texto)
        chave = codigo[0] if codigo else f"{titulo}-{prazo}"
        vagas.append({
            "id": "ups-" + re.sub(r"[^a-z0-9]+", "-", chave.lower()).strip("-"),
            "titulo": f"{titulo} (Ref. {codigo[0]})" if codigo else titulo,
            "instituicao": FONTE,
            "unidade": "",
            "cidade": "",  # tem escolas em Setúbal, no Barreiro e em Sines
            "vinculo": vinculo,
            "area": "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": ler_data(publicado[1]) if publicado else "",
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
        return ler_pagina(resposta.text, hoje)
