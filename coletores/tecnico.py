"""Coletor das bolsas do Instituto Superior Técnico (Universidade de Lisboa)."""

import re
from datetime import date, datetime

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada
from coletores.editais import completar_areas

ENDERECO = "https://drh.tecnico.ulisboa.pt/bolseiros/recrutamento/"
FONTE = "Instituto Superior Técnico"
ACEITA_ZERO = True  # conferimos o cabeçalho da tabela antes de aceitar o zero

CABECALHO = ["Nº vagas", "Tipo de bolsa", "Responsável", "Área / Projeto",
             "Edital", "Data abertura", "Prazo limite"]


def ler_data_com_pontos(texto):
    return datetime.strptime(limpar(texto), "%d.%m.%Y").date().isoformat()


def ler_bolsas(html, hoje):
    tabela = BeautifulSoup(html, "html.parser").select_one("table")
    linhas = tabela.select("tr") if tabela else []
    if not linhas or [limpar(c.text) for c in linhas[0].select("td, th")] != CABECALHO:
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for linha in linhas:
        colunas = linha.select("td")
        if len(colunas) != 8 or not limpar(colunas[0].text).isdigit():
            continue
        # A terceira coluna tem o nome do responsável: não a guardamos.
        _, tipo, _, projeto, *editais, abertura, prazo = colunas
        abertura, prazo = ler_data_com_pontos(abertura.text), ler_data_com_pontos(prazo.text)
        if not abertura <= hoje <= prazo:
            continue
        link = next(a for coluna in editais for a in coluna.select("a[href]"))
        referencia = re.search(r"IST \d{4} BL\d+", limpar(link.text)).group()
        vagas.append({
            "id": referencia.lower().replace(" ", "-"),
            "titulo": f"Bolsa de {limpar(tipo.text)}: {limpar(projeto.text)} (Ref. {referencia})",
            "instituicao": "Universidade de Lisboa",
            "unidade": "Instituto Superior Técnico",
            "cidade": "",
            "vinculo": "bolsa",
            "area": "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": link["href"],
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
        return completar_areas(ler_bolsas(resposta.text, hoje), cliente, pausa)
