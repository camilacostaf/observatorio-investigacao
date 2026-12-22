"""Bolsas que as faculdades da Universidade de Lisboa publicam só nos seus sites.

Os docentes e investigadores já vêm do portal central (ulisboa.py), por isso não os
lemos aqui. Cada faculdade é uma fonte: se um site falhar, os outros continuam.
"""

import re
import sys
from datetime import date
from types import SimpleNamespace
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import (
    PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar, pagina_inesperada)
from coletores.editais import completar
from limpeza import simplificar

BOLSA = re.compile(r"\bbolsas?\b|^BII?:", re.I)  # "BII: ..." no Instituto de Educação
DIA = r"(\d{2})/(\d{2})/(\d{4})"
PERIODO = re.compile(rf"{DIA} a {DIA}")
PERIODO_POR_EXTENSO = re.compile(
    r"(\d{1,2})(?: de ([a-zç]+))?(?: de (\d{4}))? a (\d{1,2}) de ([a-zç]+) de (\d{4})", re.I)


def ler_periodo(texto):
    """"11/05/2026 a 22/05/2026" vira duas datas AAAA-MM-DD."""
    partes = PERIODO.search(texto)
    if not partes:
        return None
    partes = partes.groups()
    return "-".join(partes[2::-1]), "-".join(partes[:2:-1])


def ler_periodo_por_extenso(texto):
    """"12 a 26 de agosto de 2024", ou "20 de dezembro a 5 de janeiro de 2027"."""
    partes = PERIODO_POR_EXTENSO.search(texto)
    if not partes:
        return None
    dia, mes, ano, dia_final, mes_final, ano_final = partes.groups()
    prazo = ler_data(f"{dia_final} {mes_final} {ano_final}")
    abertura = ler_data(f"{dia} {mes or mes_final} {ano or ano_final}")
    if abertura > prazo and not ano:  # abriu no fim do ano anterior
        abertura = ler_data(f"{dia} {mes or mes_final} {int(ano_final) - 1}")
    return abertura, prazo


def ler_letras(pagina):
    """Um acordeão por área. Cada concurso começa num h5 e segue até o próximo."""
    for titulo in pagina.select("h5"):
        area = titulo.find_previous("h2")
        textos, link = [], None
        for irmao in titulo.find_next_siblings():
            if irmao.name in ("h2", "h3", "h5"):
                break
            textos.append(limpar(irmao.get_text(" ")))
            link = link or irmao.find("a", string=re.compile("AVISO DE ABERTURA"))
        texto = " ".join(textos)
        referencia = re.search(r"Referência: ?(\S+)", texto)
        nome = re.sub(r"^Concurso para (?:a )?atribuição de (?:\w+ \(\d+\) )?", "",
                      limpar(titulo.text))
        yield {"titulo": nome, "referencia": referencia[1] if referencia else "",
               "area": limpar(area.text).removeprefix("Área de "),
               "periodo": ler_periodo(texto.split("Prazo de candidatura")[-1]
                                      if "Prazo de candidatura" in texto else ""),
               "link": link["href"] if link else ""}


def ler_educacao(pagina):
    for linha in pagina.select("tbody tr"):
        link, prazo = linha.select_one("a[href]"), linha.select_one("time")
        if link:
            titulo = re.sub("^BI: Projeto", "Bolsa de Investigação, projeto", limpar(link.text))
            yield {"titulo": titulo, "referencia": "", "area": "Educação",
                   "periodo": ("", prazo["datetime"][:10]) if prazo else None,
                   "link": link["href"]}


def ler_igot(pagina):
    for linha in pagina.select("tbody tr"):
        link, datas = linha.select_one("a[href]"), linha.select("time")
        if link:
            titulo, _, referencia = limpar(link.text).partition(" - Ref.ª ")
            # Geografia humana é ciência social, e geografia física é ciência natural.
            yield {"titulo": titulo, "referencia": referencia, "area": "a confirmar",
                   "periodo": tuple(d["datetime"][:10] for d in datas) if len(datas) == 2
                   else None, "link": link["href"]}


def ler_medicina(pagina):
    for concurso in pagina.select(".fmul-proc"):
        periodo = concurso.select_one(".fmul-proc__meta")
        link = concurso.select_one(".fmul-proc__docs a[href]")
        yield {"titulo": limpar(concurso.h4.text), "referencia": "", "area": "a confirmar",
               "periodo": ler_periodo(limpar(periodo.text)) if periodo else None,
               "link": link["href"] if link else ""}


def ler_psicologia(pagina):
    for painel in pagina.select(".vc_tta-panel"):
        titulo = limpar(painel.select_one(".vc_tta-title-text").text)
        referencia = re.search(r"FPUL\S+", titulo)
        link = painel.find("a", string=re.compile("^Edital"))
        texto = re.split("candidaturas ?:", limpar(painel.get_text(" ")), maxsplit=1)
        yield {"titulo": re.split(r" [-–] \d+ vaga", titulo)[0],
               "referencia": referencia[0] if referencia else "", "area": "Psicologia",
               "periodo": ler_periodo_por_extenso(texto[1][:80]) if len(texto) > 1 else None,
               "link": link["href"] if link else ""}


def ler_lista(html, faculdade, hoje):
    anuncios = list(faculdade.ler(BeautifulSoup(html, "html.parser")))
    # As páginas mantêm os encerrados: nenhum período lido quer dizer que o site mudou.
    if not any(anuncio["periodo"] for anuncio in anuncios):
        raise pagina_inesperada(faculdade.FONTE, html)
    vagas = []
    for anuncio in anuncios:
        titulo, referencia = anuncio["titulo"], anuncio["referencia"]
        if not BOLSA.search(titulo):
            continue
        if not anuncio["periodo"]:
            # Nos concursos antigos o prazo falta muitas vezes. Só avisamos dos deste ano.
            if hoje[:4] in titulo + referencia:
                print(f"AVISO: {faculdade.FONTE}: bolsa sem prazo legível: "
                      f"{titulo[:80]} {referencia}", file=sys.stderr)
            continue
        abertura, prazo = anuncio["periodo"]
        if not abertura <= hoje <= prazo:
            continue
        identificador = re.sub(r"[^a-z0-9]+", "-", simplificar(referencia or titulo)).strip("-")
        vagas.append({
            "id": f"{faculdade.prefixo}-{identificador[:80]}-{prazo}",
            "titulo": f"{titulo} (Ref. {referencia})" if referencia else titulo,
            "instituicao": "Universidade de Lisboa",
            "unidade": faculdade.unidade,
            "cidade": "Lisboa",
            "vinculo": "bolsa",
            "area": anuncio["area"],
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": urljoin(faculdade.endereco, anuncio["link"]),
            "fonte": faculdade.FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def criar_faculdade(prefixo, unidade, endereco, ler, pausa_nos_anuncios=None):
    """Com `pausa_nos_anuncios`, abre a página de cada bolsa para ler a área e o grau."""
    def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
        hoje = hoje or date.today().isoformat()
        with cliente or criar_cliente() as cliente:
            resposta = cliente.get(endereco)
            resposta.raise_for_status()
            vagas = ler_lista(resposta.text, faculdade, hoje)
            if pausa_nos_anuncios:
                completar(vagas, cliente, pausa and pausa_nos_anuncios)
            return vagas

    faculdade = SimpleNamespace(
        FONTE=f"ULisboa, {unidade} (bolsas)", ACEITA_ZERO=True, coletar=coletar,
        prefixo=prefixo, unidade=unidade, endereco=endereco, ler=ler)
    return faculdade


LETRAS = criar_faculdade(
    "letras", "Faculdade de Letras",
    "https://www.letras.ulisboa.pt/pt/investigacao/investigar-em-letras/bolsas-de-investigacao",
    ler_letras)
EDUCACAO = criar_faculdade(
    "ie", "Instituto de Educação", "https://www.ie.ulisboa.pt/recrutamento", ler_educacao)
IGOT = criar_faculdade(
    "igot", "Instituto de Geografia e Ordenamento do Território",
    "https://www.igot.ulisboa.pt/recrutamento", ler_igot,
    pausa_nos_anuncios=10)  # pedido no robots.txt
MEDICINA = criar_faculdade(
    "medicina", "Faculdade de Medicina",
    "https://www.medicina.ulisboa.pt/fmul/organizacao/recrutamento/bolsas/", ler_medicina)
PSICOLOGIA = criar_faculdade(
    "psicologia", "Faculdade de Psicologia",
    "https://www.psicologia.ulisboa.pt/sobre/rh/bolsas/", ler_psicologia)
