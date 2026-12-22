"""Coletor da NOVA FCT (Caparica): concursos para docentes e investigadores."""

import re
import time
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import criar_cliente, ler_data, limpar, pagina_inesperada

ENDERECO = "https://www.fct.unl.pt/faculdade/concursos/"
LISTAS = {"docentes": "docência", "investigadores": "contrato"}
FONTE = "NOVA FCT"
PAUSA = 10  # segundos, como pede o robots.txt
ACEITA_ZERO = True  # sem concursos, a página mantém o título e só some a lista

PRAZO = re.compile(r"até (?:ao )?(?:dia )?(\d{1,2} de \w+ de \d{4})")


def ler_lista(html, lista, hoje):
    pagina = BeautifulSoup(html, "html.parser")
    titulo_da_lista = pagina.select_one(".view-Concurso .view-header h2")
    if not titulo_da_lista or limpar(titulo_da_lista.text).lower() != lista:
        raise pagina_inesperada(FONTE, html)

    vagas = []
    for anuncio in pagina.select(".view-Concurso .view-content .views-row"):
        link = anuncio.select_one(".views-field-title a")
        edital = limpar(link.text)
        descricao = limpar(anuncio.select_one(".views-field-body").text)
        prazo = PRAZO.search(descricao)
        if not prazo:
            raise ValueError(f"NOVA FCT: não encontrei o prazo de {edital!r}")
        limite = ler_data(prazo.group(1))
        if limite < hoje:
            continue
        titulo = descricao.split("Candidaturas abertas")[0].strip(" .")
        vagas.append({
            "id": "nova-fct-" + re.sub(r"\W+", "-", edital.lower().replace("n.º", "")).strip("-"),
            "titulo": f"{titulo} (Ref. {edital})",
            "instituicao": "Universidade NOVA de Lisboa",
            "unidade": "Faculdade de Ciências e Tecnologia",
            "cidade": "Caparica",
            "vinculo": LISTAS[lista],
            "area": "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": "",
            "prazo": limite,
            "link_oficial": link["href"],
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA):
    hoje = hoje or date.today().isoformat()
    vagas = []
    with cliente or criar_cliente() as cliente:
        for lista in LISTAS:
            resposta = cliente.get(ENDERECO + lista)
            resposta.raise_for_status()
            vagas += ler_lista(resposta.text, lista, hoje)
            time.sleep(pausa)
    return vagas
