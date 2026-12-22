"""Coletor do IPMA (mar e atmosfera): bolsas e investigadores.

As linhas da tabela estão encaixadas umas nas outras por engano, por isso lemos o
texto pela ordem dos rótulos: Projeto, Área, Data Publicação, Data Limite.
"""

import re
import time
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import (
    DE_INVESTIGACAO, PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada)

ENDERECO = "https://www.ipma.pt/pt/recrutamento/"
LISTAS = {"bolsas": "bolsa", "investigacao": "contrato"}
FONTE = "IPMA"
ACEITA_ZERO = True  # os encerrados continuam na página e servem de conferência

DIA = r"(\d{2}-\d{2}-\d{4})"
ANUNCIO = re.compile(
    r"\| ((?:IPMA|DR)-\S+) \|(?: \|)* Projeto \| ([^|]*) \| Área \| ([^|]*) \|"
    rf" Data Publicação \| {DIA} \|(?: \|)* Data Limite Candidatura \| {DIA}")


def ler_dia(texto):
    return "-".join(reversed(texto.split("-")))


def ler_lista(html, lista, hoje):
    texto = limpar(BeautifulSoup(html, "html.parser").get_text(" | "))
    texto = re.sub(r"(\| )+", "| ", texto)
    anuncios = ANUNCIO.findall(texto)
    if not anuncios or len(anuncios) != texto.count("Data Limite Candidatura"):
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for codigo, projeto, area, abertura, prazo in anuncios:
        abertura, prazo = ler_dia(abertura), ler_dia(prazo)
        if not abertura <= hoje <= prazo:
            continue
        ano = codigo.split("-")[1]
        if lista == "bolsas":
            nome = re.sub(r"^Projeto ", "", projeto)
            titulo = f"Bolsa de Investigação, projeto {nome} (Ref. {codigo})"
            link = f"https://www.ipma.pt/opencms/pt/recrutamento/bolsas/docs/{ano}/{codigo}.pdf"
        elif DE_INVESTIGACAO.search(projeto):
            # DR-25041-2026-2 é o Aviso n.º 25041/2026/2 do Diário da República
            ato = codigo.removeprefix("DR-").rsplit("-", 2)
            titulo = f"{re.sub(r'^[0-9]+ ', '', projeto)} (Ref. Aviso {'/'.join(ato)})"
            link = ENDERECO + lista + "/"
        else:
            continue
        vagas.append({
            "id": "ipma-" + codigo.lower().removeprefix("ipma-"),
            "titulo": titulo,
            "instituicao": FONTE,
            "unidade": "",
            "cidade": "",
            "vinculo": LISTAS[lista],
            "area": area if area not in ("", "N/A") else "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": link,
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
            resposta = cliente.get(ENDERECO + lista + "/")
            resposta.raise_for_status()
            vagas += ler_lista(resposta.text, lista, hoje)
            time.sleep(pausa)
    return vagas
