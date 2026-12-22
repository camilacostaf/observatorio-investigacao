"""Coletor do INESC-ID (Lisboa): bolsas e contratos de investigação."""

import re
import sys
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import (
    DE_INVESTIGACAO, PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada)

ENDERECO = "https://www.inesc-id.pt/team/positions/"
FONTE = "INESC-ID"
ACEITA_ZERO = True  # a página diz quantas vagas tem

TIPOS = {"BI": "Bolsa de Investigação", "BII": "Bolsa de Iniciação à Investigação"}


def ler_lista(html, hoje):
    pagina = BeautifulSoup(html, "html.parser")
    paineis = pagina.select(".position-panel")
    total = re.search(r"Positions:\s*(\d+)", pagina.get_text(" "))
    if not total or int(total[1]) != len(paineis):
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for painel in paineis:
        tipo = limpar(painel.select_one(".type").text)
        link = painel.select_one(".reference a[href]")
        anuncio = limpar(painel.select_one(".reference").text)
        prazo = re.search(r"Deadline to apply:\s*(\d{4}-\d{2}-\d{2})", painel.get_text(" "))
        prazo = prazo[1] if prazo else ""
        bolsa = "grant" in tipo.lower() or "fellowship" in tipo.lower()
        if not bolsa and not DE_INVESTIGACAO.search(anuncio):
            continue
        if int(prazo[:4] or 0) > int(hoje[:4]) + 2:  # já apareceu o ano 4216
            print(f"AVISO: {FONTE}: prazo impossível ({prazo}) em {anuncio}", file=sys.stderr)
            prazo = ""
        if prazo and prazo < hoje:
            continue
        codigo = re.search(r"\b(B\w+)\|(\d{4}/\d+)|reference (\d{4}\.\d+\.\w+)", anuncio)
        if not codigo:
            raise pagina_inesperada(FONTE, html)
        titulo = anuncio
        if codigo[1]:
            projeto = re.sub(r"^.*?\d{4}/\d+[ –-]*(?:Projec?t )?", "", anuncio)
            titulo = TIPOS.get(codigo[1], f"Bolsa ({codigo[1]})") + f", projeto {projeto}"
            titulo += f" (Ref. {codigo[1]}|{codigo[2]})"
        vagas.append({
            "id": "inescid-" + re.sub(r"[^a-z0-9]+", "-", (
                codigo[3] or f"{codigo[1]}-{codigo[2]}").lower()),
            "titulo": titulo,
            "instituicao": FONTE,
            "unidade": "",
            "cidade": "Lisboa",
            "vinculo": "bolsa" if bolsa else "contrato",
            "area": "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": "",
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
        return ler_lista(resposta.text, hoje)
