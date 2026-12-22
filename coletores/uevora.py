"""Coletor da Universidade de Évora: concursos de bolsas de I&D.

A página chega sem a lista, que o navegador pede logo a seguir. Fazemos os
mesmos dois pedidos: a página e a busca que ela traz preenchida.
"""

import time
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada

ENDERECO = ("https://www.uevora.pt/investigar/Oportunidades-de-Investigacao/"
            "concursos-bolsas-id")
BUSCA = "https://www.uevora.pt/ezjscore/call/"
FONTE = "Universidade de Évora, bolsas"
ACEITA_ZERO = True  # a busca diz quantos resultados tem, mesmo quando são zero
LIMITE = 100


def montar_busca(html, hoje):
    pagina = BeautifulSoup(html, "html.parser")
    canal = pagina.select_one("#parametros-canal")
    campos = pagina.select(".search-form .filter-param")
    if not canal or not campos:
        raise pagina_inesperada(FONTE, html)
    busca = {campo["name"]: campo["value"] for campo in campos if campo.get("value")}
    return busca | {
        "id_canal": canal["data-id_canal"],
        "data_inicial": hoje,  # só o que ainda não terminou
        "language": "pt",
        "limit": str(LIMITE),
        "ezjscServer_function_arguments": "canaisservercall::pesquisa_canal_agenda",
    }


def ler_resposta(resposta, hoje):
    anuncios = resposta["result"]["data"]
    total = int(resposta["finalparams"]["total_count"] or 0)
    if resposta["result"]["state"] != 0 or len(anuncios) != total:
        raise ValueError(f"Évora: a busca anuncia {total} bolsas e devolveu {len(anuncios)}")
    vagas = []
    for anuncio in anuncios:
        # A resposta traz nomes de utilizadores do site. Só copiamos o que precisamos.
        noticia, datas = anuncio["Noticia"], anuncio["ViewNoticiaCanalEstadoDatas"]
        abertura = (datas["data_inicio_agenda"] or "")[:10]
        prazo = (datas["data_fim"] or "")[:10]
        if abertura > hoje or (prazo and prazo < hoje):
            continue
        titulo = limpar(noticia["nome"].replace("\x96", " – "))  # travessão mal gravado no site
        local = next((c["valor"] for c in noticia["Conteudo"]
                      if c["AtributoTipoNoticia"]["identificador"] == "local"), None)
        vagas.append({
            "id": f"uevora-{noticia['id']}",
            "titulo": titulo,
            "instituicao": "Universidade de Évora",
            "unidade": limpar(local),
            "cidade": "Évora",
            "vinculo": "bolsa" if "bolsa" in titulo.lower() else "a confirmar",
            "area": "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": f"{ENDERECO}?item={noticia['id']}",
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        pagina = cliente.get(ENDERECO)
        pagina.raise_for_status()
        time.sleep(pausa)
        resposta = cliente.post(BUSCA, data=montar_busca(pagina.text, hoje))
        resposta.raise_for_status()
        time.sleep(pausa)
    return ler_resposta(resposta.json(), hoje)
