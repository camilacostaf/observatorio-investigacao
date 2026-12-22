"""Coletor da Universidade Politécnica de Coimbra: docentes, investigadores e bolsas.

Os concursos vêm em parágrafos soltos. Cada um começa por um código, como
PRBI/30/2026, e vai até ao código seguinte.
"""

import re
import time
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada

ENDERECO = "https://www.ipc.pt/sobre/rh/a-decorrer-"
LISTAS = {"pessoal-docente": "docência", "investigadores": "contrato", "bolseiros": "bolsa"}
FONTE = "Universidade Politécnica de Coimbra"
ACEITA_ZERO = True  # os encerrados continuam na página e servem de conferência

CODIGO = re.compile(r"^(?:Código Concurso ?[:–-] ?)?(PR[A-Z]{2}/\d+/\d{4}(?:/\d+)?)[\s:|–-]*(.*)$")
PERIODO = re.compile(r"candidaturas?.{0,20}? (?:de|entre) (\d{1,2}) ?/(\d{1,2})(?:/(\d{4}))?"
                     r" [ae] (\d{1,2}) ?/(\d{1,2})/(\d{4})")
ATO = re.compile(r"\b(Edital|Aviso) n\.º (\d+(?:-[A-Z])?/\d{4}(?:/2)?)")
FINANCIAMENTO = re.compile(r",? (?:co)?financiad[oa] |, com o código|,? do Instituto Polit")


def ler_periodo(texto):
    encontrado = PERIODO.search(texto)
    if not encontrado:
        return None
    dia1, mes1, ano1, dia2, mes2, ano2 = (int(p) if p else None for p in encontrado.groups())
    # "de 13/11 a 30/12/2026": o ano só vem no fim. De dezembro a janeiro, é o anterior.
    ano1 = ano1 or (ano2 - 1 if mes1 > mes2 else ano2)
    return date(ano1, mes1, dia1).isoformat(), date(ano2, mes2, dia2).isoformat()


def separar_concursos(html):
    concursos = []
    for paragrafo in BeautifulSoup(html, "html.parser").select(".text-editor p"):
        if paragrafo.p:
            continue  # parágrafo que contém outros: leríamos tudo duas vezes
        texto = limpar(paragrafo.text)
        inicio = CODIGO.match(texto)
        if inicio:
            concursos.append({"codigo": inicio[1], "textos": [inicio[2]], "links": []})
        elif concursos and texto:
            concursos[-1]["textos"].append(texto)
        if concursos:
            concursos[-1]["links"] += paragrafo.select("a[href^=http]")
    return concursos


def ler_lista(html, lista, hoje):
    vagas, com_periodo = [], 0
    for concurso in separar_concursos(html):
        periodo = ler_periodo(" ".join(concurso["textos"]))
        if not periodo:
            continue  # só o júri foi nomeado
        com_periodo += 1
        abertura, prazo = periodo
        if not abertura <= hoje <= prazo or "revogado" in " ".join(concurso["textos"]):
            continue

        # O título fica entre o código e o parágrafo do período.
        partes = []
        for texto in concurso["textos"]:
            if PERIODO.search(texto):
                break
            partes.append(texto)
        titulo = FINANCIAMENTO.split(limpar(" ".join(partes)))[0].strip(" .,–")
        segmentos = [s for s in re.split(r" ?\| ?", titulo) if s != "Concurso documental"]
        unidade = segmentos.pop() if len(segmentos) > 2 else ""
        nome = ", ".join(segmentos)
        atos = [ATO.search(t) for t in concurso["textos"] if "júri" not in t.lower()]
        ato = next((a for a in atos if a), None)
        referencia = f"{ato[1]} n.º {ato[2]}" if ato else concurso["codigo"]
        edital = next((a["href"] for a in concurso["links"]
                       if re.match(r"edital|aviso", limpar(a.text), re.I)), None)
        vagas.append({
            # O código repete-se quando o concurso reabre; a data distingue os dois.
            "id": f"upc-{concurso['codigo'].replace('/', '-').lower()}-{abertura}",
            "titulo": f"{nome[:1].upper()}{nome[1:]} (Ref. {referencia})",
            "instituicao": FONTE,
            "unidade": unidade,
            "cidade": "",  # tem uma escola em Oliveira do Hospital
            "vinculo": LISTAS[lista],
            "area": "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": edital or ENDERECO + lista + "/",
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    if not com_periodo:
        raise pagina_inesperada(FONTE, html)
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
