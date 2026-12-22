"""Coletor da Universidade de Lisboa: docentes, investigadores e bolseiros.

O portal reúne as faculdades. Os concursos de técnicos e dirigentes têm páginas
próprias, que não visitamos. As bolsas do Técnico estão noutro site.
"""

import time
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import criar_cliente, limpar, pagina_inesperada

ENDERECO = "https://www.ulisboa.pt/info/"
FONTE = "Universidade de Lisboa"
PAUSA = 10  # pedida no robots.txt do site
MAXIMO_DE_PAGINAS = 20

LISTAS = {
    "concursos-para-docentes": "docência",
    "concursos-para-investigadores": "contrato",
    "concursos-para-bolseiros": "bolsa",
}
COLUNAS = ["Código", "Designação", "Vagas", "Categoria", "Data Limite", "Documento Principal"]
SEM_UNIDADE = {"Sem unidade associada", "Serviços Centrais"}


def ler_lista(html, vinculo, hoje):
    """Devolve as vagas abertas e quantas linhas a página tem no total."""
    tabelas = BeautifulSoup(html, "html.parser").select("table.views-table")
    vagas, linhas = [], 0
    for tabela in tabelas:
        if [limpar(c.text) for c in tabela.select("thead th")] != COLUNAS:
            raise pagina_inesperada(FONTE, html)
        unidade = limpar((tabela.caption or tabela.find_previous(["h2", "h3"])).text)
        for linha in tabela.select("tbody tr"):
            linhas += 1
            data = linha.select_one(".views-field-field-date time")
            prazo = data["datetime"][:10] if data else ""
            if prazo and prazo < hoje:
                continue
            link = linha.select_one(".views-field-field-title-long a")
            codigo = limpar(linha.select_one(".views-field-field-initials").text)
            # O título repete o código no início; passa para o fim, como nas outras fontes.
            titulo = limpar(link.text).removeprefix(codigo).lstrip(" -–:,.")
            vagas.append({
                "id": "ulisboa-" + link["href"].rstrip("/").split("/")[-1],
                "titulo": f"{titulo} (Ref. {codigo})" if codigo else titulo,
                "instituicao": "Universidade de Lisboa",
                "unidade": "" if unidade in SEM_UNIDADE else unidade,
                "cidade": "",
                "vinculo": vinculo,
                "area": "a confirmar",  # vem no título; a limpeza encontra-a
                "grau_exigido": "desconhecido",
                "data_abertura": "",
                "prazo": prazo,
                "link_oficial": urljoin(ENDERECO, link["href"]),
                "fonte": FONTE,
                "primeira_vez_visto": hoje,
                "ultima_vez_visto": hoje,
            })
    return vagas, linhas


def coletar(hoje=None, cliente=None, pausa=PAUSA):
    hoje = hoje or date.today().isoformat()
    vagas = {}
    with cliente or criar_cliente() as cliente:
        for lista, vinculo in LISTAS.items():
            for numero in range(MAXIMO_DE_PAGINAS):
                resposta = cliente.get(ENDERECO + lista, params={"page": numero})
                resposta.raise_for_status()
                time.sleep(pausa)
                abertas, linhas = ler_lista(resposta.text, vinculo, hoje)
                # Os encerrados continuam na lista, então a primeira página nunca vem vazia.
                if not linhas and numero == 0:
                    raise pagina_inesperada(FONTE, resposta.text)
                vagas.update({v["id"]: v for v in abertas})
                if f"page={numero + 1}" not in resposta.text:
                    break
    return list(vagas.values())
