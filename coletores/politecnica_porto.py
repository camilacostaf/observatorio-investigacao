"""Bolsas de duas escolas do Politécnico do Porto: Educação (ESE) e Saúde (ESS).

As páginas não mostram o prazo, que só está no edital em PDF. Os docentes ficam de fora:
já vêm do Diário da República.
"""

import re
import sys
import time
from datetime import date
from types import SimpleNamespace
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada
from coletores.editais import achar_area, achar_periodo, ler_pdf
from limpeza import simplificar

# A ESS não tira as bolsas antigas da lista, e publica duas ou três por mês. As oito
# mais novas cobrem mais de dois meses, e um concurso dura poucas semanas.
MAXIMO_DE_EDITAIS = 8
REFERENCIA = re.compile(r"/(BI[A-Z]*)/(\d{4})/(\d+)\(PT\)$")
TIPOS = {"BI": "Bolsa de Investigação", "BII": "Bolsa de Iniciação à Investigação",
         "BIPD": "Bolsa de Investigação Pós-Doutoral"}


def ler_lista_da_ess(html):
    """Devolve as bolsas mais novas, pela numeração das referências."""
    bolsas = {}
    for link in BeautifulSoup(html, "html.parser").select("a[href$='.pdf']"):
        texto = re.sub(r"\s", "", link.text)  # "ESS/TBIO/ VR4Health/... (PT)"
        referencia = REFERENCIA.search(texto)
        if referencia:
            tipo, ano, numero = referencia.groups()
            bolsas[(int(ano), int(numero))] = {
                "codigo": f"{tipo}-{ano}-{numero}".lower(),
                "titulo": f"{TIPOS.get(tipo, f'Bolsa ({tipo})')} "
                          f"(Ref. {texto.removesuffix('(PT)')})",
                "edital": link["href"], "pagina": link["href"]}
    if not bolsas:
        raise pagina_inesperada(ESS.FONTE, html)
    return [bolsas[chave] for chave in sorted(bolsas, reverse=True)[:MAXIMO_DE_EDITAIS]]


def ler_lista_da_ese(html):
    """Só as ligações entre "Concursos abertos" e "Concursos terminados"."""
    abertos = re.search(r"CONCURSOS ABERTOS(.*?)CONCURSOS TERMINADOS", html, re.S | re.I)
    if not abertos:
        raise pagina_inesperada(ESE.FONTE, html)
    bolsas = {}
    for link in BeautifulSoup(abertos[1], "html.parser").select("a[href]"):
        titulo = limpar(link.text)
        if re.match(r"(?:\d+ )?bolsas? ", titulo, re.I):
            codigo = re.sub(r"[^a-z0-9]+", "-", simplificar(titulo)).strip("-")[:80]
            bolsas[link["href"]] = {
                "codigo": codigo, "titulo": re.sub(r"^\d+ ", "", titulo),
                "edital": "", "pagina": link["href"]}
    return list(bolsas.values())


def achar_edital(html, endereco):
    for link in BeautifulSoup(html, "html.parser").select("a[href*='.pdf']"):
        if limpar(link.text).lower().startswith("edital"):
            return urljoin(endereco, link["href"])
    return ""


def montar_vaga(bolsa, texto, escola, hoje):
    """Devolve None se o edital não disser o período ou se a bolsa não estiver aberta."""
    periodo = achar_periodo(texto)
    if not periodo:
        print(f"AVISO: {escola.FONTE}: edital sem prazo legível: {bolsa['titulo'][:100]}",
              file=sys.stderr)
        return None
    abertura, prazo = periodo
    if not abertura <= hoje <= prazo:
        return None
    return {
        # Com a abertura, e não o prazo: uma prorrogação não pode parecer uma vaga nova.
        "id": f"{escola.sigla}-{bolsa['codigo']}-{abertura}",
        "titulo": bolsa["titulo"],
        "instituicao": "Universidade Técnica do Porto",
        "unidade": escola.unidade,
        "cidade": "Porto",
        "vinculo": "bolsa",
        "area": achar_area(texto),
        "grau_exigido": "desconhecido",
        "data_abertura": abertura,
        "prazo": prazo,
        "link_oficial": bolsa["pagina"],
        "fonte": escola.FONTE,
        "primeira_vez_visto": hoje,
        "ultima_vez_visto": hoje,
    }


def criar_escola(sigla, unidade, endereco, ler_lista):
    def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
        hoje = hoje or date.today().isoformat()
        vagas = []
        with cliente or criar_cliente() as cliente:
            def baixar(link):
                resposta = cliente.get(link)
                resposta.raise_for_status()
                time.sleep(pausa)
                return resposta

            for bolsa in ler_lista(baixar(endereco).text):
                edital = bolsa["edital"] or achar_edital(
                    baixar(bolsa["pagina"]).text, bolsa["pagina"])
                texto = ler_pdf(baixar(edital).content) if edital else ""
                vaga = montar_vaga(bolsa, texto, escola, hoje)
                if vaga:
                    vagas.append(vaga)
        return vagas

    # Zero é normal: as bolsas antigas continuam nas páginas e servem de conferência.
    escola = SimpleNamespace(FONTE=f"{sigla.upper()} do Porto (bolsas)", ACEITA_ZERO=True,
                             coletar=coletar, sigla=sigla, unidade=unidade)
    return escola


ESE = criar_escola(
    "ese", "Escola Superior de Educação",
    "https://www.ese.ipp.pt/anuncios/concursos/bolsas-de-investigacao-1/bolsas-de-investigacao",
    ler_lista_da_ese)
ESS = criar_escola(
    "ess", "Escola Superior de Saúde",
    "https://www.ess.ipp.pt/e2s/recrutamento/bolsas-de-investigacao/bolsas-de-investigacao",
    ler_lista_da_ess)
