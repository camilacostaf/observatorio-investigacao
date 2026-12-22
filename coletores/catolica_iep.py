"""Coletor do Instituto de Estudos Políticos da Universidade Católica, em Lisboa."""

import re
import sys
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import (
    PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar, pagina_inesperada)

ENDERECO = "https://iep.lisboa.ucp.pt/pt-pt/concursos"
FONTE = "Católica, Instituto de Estudos Políticos"
ACEITA_ZERO = True  # publica um ou dois concursos por ano

EDITAL = re.compile(r"Edital/(\d+/\d{4})")
PRAZO = re.compile(r"Prazo: ?(\d{1,2} (?:de )?[a-zç]+ (?:de )?\d{4})", re.I)


def ler_lista(html, hoje):
    conteudo = BeautifulSoup(html, "html.parser").find(
        lambda e: e.name == "div" and "field-body" in e.get("class", [])
        and "Concursos Abertos" in e.text)
    if not conteudo or "Concursos Passados" not in conteudo.text:
        raise pagina_inesperada(FONTE, html)
    abertos = str(conteudo).split("Concursos Abertos")[1].split("Concursos Passados")[0]
    vagas = []
    # Cada concurso é um parágrafo com o título e o prazo, seguido do link do edital.
    for paragrafo in BeautifulSoup(abertos, "html.parser").select("p"):
        texto = limpar(paragrafo.get_text(" "))
        if "Prazo" not in texto:
            continue
        edital, prazo = EDITAL.search(texto), PRAZO.search(texto)
        if not edital or not prazo:
            print(f"AVISO: {FONTE}: concurso sem número ou sem ano no prazo: {texto[:100]}",
                  file=sys.stderr)
            continue
        prazo = ler_data(prazo[1])
        if prazo < hoje:
            continue
        titulo = texto.split("Prazo")[0].replace(" - Edital", ", Edital").strip()
        if "bolsa" in titulo.lower():
            vinculo = "bolsa"
        else:
            vinculo = "docência" if "professor" in titulo.lower() else "contrato"
        link = paragrafo.find_next("a", string=re.compile("edital", re.I))
        vagas.append({
            "id": "catolica-iep-" + edital[1].replace("/", "-"),
            "titulo": titulo,
            "instituicao": "Universidade Católica Portuguesa",
            "unidade": "Instituto de Estudos Políticos",
            "cidade": "Lisboa",
            "vinculo": vinculo,
            "area": "Ciência Política e Relações Internacionais",
            "grau_exigido": "desconhecido",
            "data_abertura": "",
            "prazo": prazo,
            "link_oficial": urljoin(ENDERECO, link["href"]) if link else ENDERECO,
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
