"""Coletor do INESC TEC (Porto): bolsas e contratos de investigação.

A lista do site vem de um endereço que o robots.txt bloqueia (/api/), e não a usamos.
O mesmo robots.txt indica um mapa do site com o endereço de cada vaga. Os números são
sequenciais (AE2026-0395), então lemos da mais nova para trás e paramos quando só
houver vencidas.
"""

import re
import time
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import (
    DE_INVESTIGACAO, PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar, pagina_inesperada)

MAPA = "https://inesctec.pt/opportunities/sitemap.xml"
FONTE = "INESC TEC"
ACEITA_ZERO = False
VENCIDAS_SEGUIDAS = 45  # em 22/12/2026 havia uma aberta depois de 41 vencidas
MAXIMO_DE_PAGINAS = 130

PERIODO = re.compile(r"Desde (\d+ de \w+ de \d{4}) até (\d+ de \w+ de \d{4})")

# "Habilitações Académicas Mestrado Licenciatura Perfil Mínimo": aceita os dois
HABILITACOES = re.compile(r"Habilitações Académicas ((?:(?:Licenciatura|Mestrado|Doutoramento) ?)+)")


def achar_grau(texto):
    """Devolve o grau mais baixo que a vaga aceita."""
    aceites = HABILITACOES.search(texto)
    return next((grau for grau in ("licenciatura", "mestrado", "doutoramento")
                 if aceites and grau in aceites[1].lower()), "desconhecido")


def ler_mapa(xml):
    enderecos = set(re.findall(
        r'https://inesctec\.pt/pt-PT/junte-se-a-nos/oportunidades/AE\d{4}-\d+', xml))
    if not enderecos:
        raise pagina_inesperada(FONTE, xml)
    return sorted(enderecos, reverse=True)


def ler_vaga(html, endereco, hoje):
    """Devolve (está aberta ou por abrir, vaga ou None)."""
    pagina = BeautifulSoup(html, "html.parser").select_one("main")
    tipo = limpar(pagina.h1.text) if pagina and pagina.h1 else ""
    periodo = PERIODO.search(limpar(pagina.get_text(" "))) if pagina else None
    if not tipo or not periodo:
        raise pagina_inesperada(FONTE, html)
    abertura, prazo = (ler_data(dia) for dia in periodo.groups())
    if prazo < hoje:
        return False, None
    bolsa = re.search(r"\(B\w+\)", tipo)
    if abertura > hoje or not (bolsa or DE_INVESTIGACAO.search(tipo)):
        return True, None
    # A seguir a "Estrutura" vem o nome do centro. O do orientador vem depois: não guardar.
    estrutura = pagina.find("h3", string=re.compile("Estrutura"))
    centro = limpar(estrutura.find_next("h4").text) if estrutura else ""
    codigo = endereco.rsplit("/", 1)[1]
    titulo = f"Bolsa de {tipo}" if bolsa else tipo
    return True, {
        "id": "inesctec-" + codigo.lower(),
        "titulo": f"{titulo}{', ' + centro if centro else ''} (Ref. {codigo})",
        "instituicao": FONTE,
        "unidade": centro,
        "cidade": "",  # tem polos no Porto, em Braga e em Vila Real
        "vinculo": "bolsa" if bolsa else "contrato",
        "area": centro or "a confirmar",
        "grau_exigido": achar_grau(limpar(pagina.get_text(" "))),
        "data_abertura": abertura,
        "prazo": prazo,
        "link_oficial": endereco,
        "fonte": FONTE,
        "primeira_vez_visto": hoje,
        "ultima_vez_visto": hoje,
    }


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    vagas, vencidas = [], 0
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(MAPA)
        resposta.raise_for_status()
        for endereco in ler_mapa(resposta.text)[:MAXIMO_DE_PAGINAS]:
            time.sleep(pausa)
            resposta = cliente.get(endereco)
            resposta.raise_for_status()
            aberta, vaga = ler_vaga(resposta.text, endereco, hoje)
            vencidas = 0 if aberta else vencidas + 1
            if vaga:
                vagas.append(vaga)
            if vencidas == VENCIDAS_SEGUIDAS:
                break
    return vagas
