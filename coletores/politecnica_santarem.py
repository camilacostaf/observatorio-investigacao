"""Coletor da Universidade Politécnica de Santarém: só bolsas de investigação."""

import re
import unicodedata
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import (
    PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar, pagina_inesperada)

ENDERECO = "https://www.unisantarem.pt/idi/bolsas-de-investigacao/"
FONTE = "Universidade Politécnica de Santarém"
ACEITA_ZERO = True  # as encerradas continuam na página e servem de conferência

REFERENCIA = re.compile(r"Ref\.ª (\S+)(?: – (.+?))? – \d+ [Vv]agas?")
# "22 de dezembro de 2026 a 08 de janeiro de 2027" ou "de 02 a 13 de novembro de 2026"
PRAZO = re.compile(r"Prazo de candidatura: (?:de )?(\d{1,2}(?: de \w+)?(?: de \d{4})?)"
                   r" a (\d{1,2}) de (\w+) de (\d{4})", re.I)


def ler_periodo(texto):
    encontrado = PRAZO.search(texto)
    if not encontrado:
        return None
    inicio, dia, mes, ano = encontrado.groups()
    partes = inicio.split(" de ")  # o mês e o ano só vêm quando são diferentes
    partes += [mes, ano][len(partes) - 1:]
    return ler_data(" de ".join(partes)), ler_data(f"{dia} de {mes} de {ano}")


def ler_lista(html, hoje):
    vagas, com_periodo = [], 0
    for paragrafo in BeautifulSoup(html, "html.parser").select("p"):
        referencia = REFERENCIA.match(limpar(paragrafo.text))
        detalhes = paragrafo.find_next_sibling("ul") if referencia else None
        periodo = ler_periodo(limpar(detalhes.get_text(" "))) if detalhes else None
        if not periodo:
            continue
        com_periodo += 1
        abertura, prazo = periodo
        if not abertura <= hoje <= prazo:
            continue
        campos = dict(limpar(item.text).split(": ", 1)
                      for item in detalhes.select("li") if ": " in item.text)
        projeto = campos.get("Projeto", "").split(" – ")[0]
        link = detalhes.select_one("a[href]")
        codigo = referencia[1]
        sem_acentos = unicodedata.normalize("NFKD", codigo).encode("ascii", "ignore").decode()
        titulo = referencia[2] or "Bolsa de Investigação"
        titulo += f", projeto {projeto}" if projeto else ""
        vagas.append({
            "id": "upsantarem-" + re.sub(r"[^a-z0-9]+", "-", sem_acentos.lower()),
            "titulo": f"{titulo} (Ref. {codigo})",
            "instituicao": FONTE,
            "unidade": "",
            "cidade": "",  # tem uma escola em Rio Maior
            "vinculo": "bolsa",
            "area": campos.get("Área Científica", "a confirmar").rstrip(" ;."),
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": link["href"] if link else ENDERECO,
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    if not com_periodo:
        raise pagina_inesperada(FONTE, html)
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(ENDERECO)
        resposta.raise_for_status()
        return ler_lista(resposta.text, hoje)
