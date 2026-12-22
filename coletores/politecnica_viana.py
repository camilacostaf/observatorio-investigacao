"""Coletor da Universidade Politécnica de Viana do Castelo.

Uma página só, com três grupos (docentes e investigadores, técnicos, bolsas), cada um
dividido por anos. Dentro de cada ano, cada vaga é uma secção.
"""

import re
import sys
from datetime import date
from urllib.parse import unquote

from bs4 import BeautifulSoup

from coletores.comum import (
    PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar, pagina_inesperada)

ENDERECO = "https://www.ipvc.pt/ipvc/servicos/recursos-humanos/procedimentos-concursais/"
FONTE = "Universidade Politécnica de Viana do Castelo"
ACEITA_ZERO = True  # as encerradas continuam na página e servem de conferência
GRUPOS = ("Pessoal Docente e Investigador", "Bolsas de Investigação")

PRAZO = re.compile(r"[Pp]razo de candidaturas(?: decorre até(?: ao dia)?|:) "
                   r"(\d{1,2} (?:de )?[A-Za-zç]+ de \d{4})")
ATO = re.compile(r"^(Edital|Aviso)[^\d]*n\.º (\d+/\d{4}(?:/2)?)")
CARGO = re.compile(r"(?:professor|investigador).*?(?= OE\d{6}/|$)", re.I)
# Fórmulas jurídicas iguais em todos os editais, que só alongam o título.
FORMULAS = re.compile(r",? (?:na modalidade|em regime) de contrato.*?(?=,? para o grupo|$)"
                      r"|,? do mapa de pessoal.*$|,? nos termos do.*$", re.I)
TIPOS = {"BIPD": "Bolsa de Investigação Pós-Doutoral",
         "BII": "Bolsa de Iniciação à Investigação",
         "BI": "Bolsa de Investigação"}


def ler_docencia(texto):
    ato, cargo = ATO.search(texto), CARGO.search(texto)
    if not ato or not cargo:
        return None
    titulo = FORMULAS.sub("", cargo[0]).strip(" .,")
    referencia = f"{ato[1]} n.º {ato[2]}"
    return {
        "id": f"upvc-{ato[1].lower()}-{ato[2].replace('/', '-')}",
        "titulo": f"{titulo[0].upper()}{titulo[1:]} (Ref. {referencia})",
        "vinculo": "contrato" if titulo.lower().startswith("investigador") else "docência",
        "area": "a confirmar",
        "grau_exigido": "desconhecido",
    }


def ler_bolsa(texto, documento):
    area = re.search(r"Área(?: Científica)? ?: ?(.+?)\.? (?=Projeto|A Universidade|Consultar)",
                     texto)
    area = area[1] if area else "a confirmar"
    no_titulo = re.sub(r"^(?:Licenciatura|Mestrado) em ", "", area)
    referencia = re.search(r"Referência ?: ?(.+?) Área", texto)
    if referencia:
        codigo = referencia[1].replace(" ", "")
        tipo = TIPOS.get(codigo.split("_")[0], "Bolsa de Investigação")
        titulo, chave = f"{tipo} em {no_titulo} (Ref. {codigo})", codigo
    else:
        # Sem referência, só o nome do edital distingue uma bolsa da outra.
        titulo = f"{texto.split(' Área')[0]} em {no_titulo}"
        parceira = re.search(r"\be na (.+?), membro da", texto)
        titulo += f", com a {parceira[1]}" if parceira else ""
        chave = re.sub(r"\.pdf$", "", unquote(documento).split("/")[-1], flags=re.I)
    return {
        "id": "upvc-" + re.sub(r"[^a-z0-9]+", "-", chave.lower()).strip("-"),
        "titulo": titulo,
        "vinculo": "bolsa",
        "area": area,
        "grau_exigido": "desconhecido",
    }


def ler_pagina(html, hoje):
    """Devolve (vagas abertas, vagas do ano sem prazo indicado)."""
    pagina = BeautifulSoup(html, "html.parser")
    for dica in pagina.select(".glossary-tooltip-content"):
        dica.decompose()  # texto escondido, que só aparece ao passar o rato
    vagas, sem_prazo, com_prazo, grupo = [], [], 0, ""
    for bloco in pagina.select(".text-item"):
        titulo = limpar(bloco.select_one(".item__title").text)
        ano = re.fullmatch(r"\W*(\d{4})", titulo)
        if not ano:
            grupo = titulo
            continue
        if grupo not in GRUPOS:
            continue
        for secao in bloco.select(".section__content"):
            texto = limpar(secao.get_text(" "))
            if not texto:
                continue
            documento = secao.select_one("a[href*='/uploads/']")
            prazo = PRAZO.search(texto)
            if not prazo:
                if ano[1] == hoje[:4]:
                    sem_prazo.append(texto[:22])
                continue
            com_prazo += 1
            prazo = ler_data(prazo[1])
            if prazo < hoje or "Anulação" in texto:
                continue
            link = documento["href"] if documento else ENDERECO
            vaga = ler_docencia(texto) if grupo == GRUPOS[0] else ler_bolsa(texto, link)
            if not vaga:
                raise pagina_inesperada(FONTE, html)
            vagas.append({
                "id": vaga["id"], "titulo": vaga["titulo"],
                "instituicao": FONTE,
                "unidade": "",
                "cidade": "",  # tem escolas em cinco concelhos
                "vinculo": vaga["vinculo"], "area": vaga["area"],
                "grau_exigido": vaga["grau_exigido"],
                "data_abertura": "",
                "prazo": prazo,
                "link_oficial": link,
                "fonte": FONTE,
                "primeira_vez_visto": hoje,
                "ultima_vez_visto": hoje,
            })
    if not com_prazo:
        raise pagina_inesperada(FONTE, html)
    return vagas, sem_prazo


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(ENDERECO)
        resposta.raise_for_status()
    vagas, sem_prazo = ler_pagina(resposta.text, hoje)
    if sem_prazo:
        print(f"{FONTE}: {len(sem_prazo)} vagas sem prazo ficaram de fora.", file=sys.stderr)
    return vagas
