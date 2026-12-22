"""Coletor do REM, consórcio de investigação em Economia e Matemática do ISEG.

A página junta as vagas abertas e as antigas, todas com a data de fecho. Não dependemos
do título de cada secção: vale a data.
"""

import re
import sys
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import (
    DE_INVESTIGACAO, PAUSA_SEGUNDOS, achar_datas_em_ingles, criar_cliente, limpar,
    pagina_inesperada)

ENDERECO = "https://rem.rc.iseg.ulisboa.pt/jobs/"
FONTE = "REM (ISEG)"
ACEITA_ZERO = True  # a lista de vagas antigas serve de conferência

BOLSA = re.compile(r"fellowship|scholarship|grant|\bbolsas?\b|\bB(?:IM|PD|I)\b", re.I)
CONTRATO = re.compile(rf"{DE_INVESTIGACAO.pattern}|doctorate", re.I)
NUMERO = re.compile(r"REM_JOB_(\d+)_(\d{4})", re.I)


def ler_lista(html, hoje):
    itens = [item for item in BeautifulSoup(html, "html.parser").select("li")
             if "Closing date" in item.get_text() and item.select_one("a[href]")]
    if not itens:
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for item in itens:
        link = item.select_one("a[href]")
        titulo, numero = limpar(link.get_text(" ")), NUMERO.search(link["href"])
        fecho = limpar(item.get_text(" ")).partition("Closing date")[2]
        datas = achar_datas_em_ingles(fecho)
        bolsa = BOLSA.search(titulo)
        if not numero or not (bolsa or CONTRATO.search(titulo)):
            continue  # atas de concursos e gestores de ciência
        if not datas:
            print(f"AVISO: {FONTE}: vaga sem prazo legível: {titulo[:100]}", file=sys.stderr)
            continue
        if datas[-1] < hoje:
            continue
        referencia = f"REM_JOB_{numero[1]}_{numero[2]}"
        vagas.append({
            "id": f"rem-{numero[1]}-{numero[2]}",
            "titulo": f"{titulo} (Ref. {referencia})",
            "instituicao": "Universidade de Lisboa",
            "unidade": "ISEG, Research in Economics and Mathematics (REM)",
            "cidade": "Lisboa",
            "vinculo": "bolsa" if bolsa else "contrato",
            # O REM tem Economia e Matemática, e a página não diz qual é a da vaga.
            "area": "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": "",
            "prazo": datas[-1],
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
        return ler_lista(resposta.text, hoje)
