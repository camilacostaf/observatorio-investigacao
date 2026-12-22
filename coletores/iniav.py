"""Coletor do INIAV (agricultura e veterinária): bolsas e investigadores."""

import re
import time
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import (
    DE_INVESTIGACAO, PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada)

ENDERECO = "https://www.iniav.pt/"
LISTAS = {"bolsas-estagios": "bolsa", "procedimentos-concursais-e-de-mobilidade": "contrato"}
FONTE = "INIAV"
ACEITA_ZERO = True  # os encerrados do ano continuam na página e servem de conferência

# Cada anúncio começa num título: "Anúncio nº 44/2026/BI" ou "Aviso (extrato) n.º 25480/2026/2"
CORTE = re.compile(r"(?=<h4(?:(?!</h4>).)*?(?:Anúncio|Aviso))", re.S)
CODIGO = re.compile(r"(?:Anúncio|Aviso)[^\d]*(\d+(?:-\w)?/\d{4}(?:/\w+)?)")
DATAS = re.compile(r"abertura das candidaturas: ?(\d{2})-(\d{2})-(\d{4}).*?"
                   r"encerramento das candidaturas: ?(\d{2})-(\d{2})-(\d{4})")


def ler_lista(html, lista, hoje):
    conteudo = BeautifulSoup(html, "html.parser").select_one(".com-content-article__body")
    pedacos = CORTE.split(str(conteudo))[1:] if conteudo else []
    if not pedacos:
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for pedaco in pedacos:
        pedaco = BeautifulSoup(pedaco, "html.parser")
        texto = limpar(pedaco.get_text(" "))
        codigo, datas = CODIGO.search(texto), DATAS.search(texto)
        if not codigo or not datas:
            raise pagina_inesperada(FONTE, html)
        abertura = "-".join(datas.groups()[2::-1])
        prazo = "-".join(datas.groups()[:2:-1])
        if not abertura <= hoje <= prazo:
            continue
        descricao = next((limpar(p.text) for p in pedaco.select("p")
                          if re.match(r"(Concurso|Procedimento)", limpar(p.text))), "")
        area = "a confirmar"
        if lista == "bolsas-estagios":
            tipo = re.search(r"atribuição de (.+?) no âmbito", descricao)
            projeto = re.search(r"no âmbito do (?:projeto(?: de investigação)?)\s*(.+)",
                                descricao, re.I)
            titulo = tipo[1] if tipo else "Bolsa de Investigação"
            titulo += f", projeto {projeto[1].rstrip(' .')}" if projeto else ""
            referencia = codigo[1]
        else:
            cargo = re.search(r"Investigador(?:/a)? \w+|Assistente de [Ii]nvestigação", descricao)
            if not cargo or not DE_INVESTIGACAO.search(descricao):
                continue  # técnicos e assistentes técnicos
            area = re.search(r"área científica (?:INIAV, I\. ?P\., )?(?:de |da )?(.+?), n[oa] ",
                             descricao)
            area = area[1] if area else "a confirmar"
            titulo = cargo[0] + (f", {area}" if area != "a confirmar" else "")
            referencia = f"Aviso {codigo[1]}"
        link = pedaco.select_one("h4 a[href]")
        vagas.append({
            "id": "iniav-" + re.sub(r"[^a-z0-9]+", "-", codigo[1].lower()),
            "titulo": f"{titulo} (Ref. {referencia})",
            "instituicao": FONTE,
            "unidade": "",
            "cidade": "",  # tem polos em Oeiras, Santarém, Elvas, Alcobaça, Vairão e Dois Portos
            "vinculo": LISTAS[lista],
            "area": area,
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": urljoin(ENDERECO, link["href"]) if link else ENDERECO + lista,
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    vagas = []
    with cliente or criar_cliente() as cliente:
        for lista in LISTAS:
            resposta = cliente.get(ENDERECO + lista)
            resposta.raise_for_status()
            vagas += ler_lista(resposta.text, lista, hoje)
            time.sleep(pausa)
    return vagas
