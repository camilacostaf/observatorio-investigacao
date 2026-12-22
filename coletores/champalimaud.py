"""Coletor da Fundação Champalimaud (Lisboa): bolsas e contratos de investigação.

A página de vagas pede a lista em JSON ao próprio site. Fazemos o mesmo pedido e abrimos
só as vagas de investigação, porque o prazo está na página de cada uma.

A lista mistura investigação com enfermagem, técnicos e plataformas, que ficam de fora.
"""

import json
import re
import sys
import time
from datetime import date, timedelta

from bs4 import BeautifulSoup

from coletores.comum import (
    DE_INVESTIGACAO, PAUSA_SEGUNDOS, achar_datas_em_ingles, criar_cliente, limpar)

PAGINA = "https://www.fchampalimaud.org/open-positions"
LISTA = "https://www.fchampalimaud.org/get-offers"
FONTE = "Fundação Champalimaud"
ACEITA_ZERO = True  # a lista tem sempre vagas clínicas ou técnicas, e serve de conferência

BLOCOS = "8"  # cada bloco são 9 vagas, e a resposta traz todos os blocos até este
# O site esquece vagas na lista: em 22/12/2026 ainda mostrava uma de 2023. E muitas dizem
# "até ser preenchida". Passado este tempo, não confiamos que continuem abertas.
DIAS_NA_LISTA = 180
INVESTIGACAO = "161"  # número da área "Research" no site
INVESTIGADOR = re.compile(rf"{DE_INVESTIGACAO.pattern}|investigator|group leader", re.I)
TECNICO = re.compile(r"technician|technical|platform", re.I)
BOLSA = re.compile(r"fellowship|scholarship|studentship|grant", re.I)
SEM_DATA = re.compile(r"fil+ed|fulfil+ed|ongoing|rolling", re.I)
AREA = re.compile(r"Research Fields?:? (.{3,150}?) (?:Education Level|Years of)", re.I)
GRAUS = [("doutoramento", r"ph\.?d|doctora"), ("mestrado", r"master|msc"),
         ("licenciatura", r"bachelor|bsc|degree")]


def ler_lista(dados, hoje):
    """Devolve as ofertas que podem ser de investigação."""
    ofertas = dados.get("data")
    if not ofertas:
        raise ValueError(f"{FONTE}: a lista veio vazia. Verificar o site.")
    limite = (date.fromisoformat(hoje) - timedelta(days=DIAS_NA_LISTA)).isoformat()
    return [o for o in ofertas
            if achar_datas_em_ingles(o["date"])[0] >= limite
            and o["area"]["id"] == INVESTIGACAO
            and not TECNICO.search(f"{o['title']} {o['category']}")]


def ler_campos(html):
    """Junta os rótulos sublinhados ou em negrito ao texto que vem depois deles."""
    campos = {}
    for rotulo in BeautifulSoup(html, "html.parser").select("u, strong, b"):
        nome = limpar(rotulo.get_text(" ")).lower()
        if not nome.endswith(":"):
            continue
        valor = []
        for vizinho in rotulo.next_siblings:
            if vizinho.name in ("br", "u", "strong", "b"):
                break
            valor.append(vizinho.get_text(" "))
        campos.setdefault(nome.rstrip(" :"), limpar(" ".join(valor)))
    return campos


def montar_vaga(oferta, html, hoje):
    campos = ler_campos(html)
    titulo, fecho = limpar(oferta["title"]), campos.get("application closing date", "")
    tipo = next((v for n, v in campos.items() if n.startswith("number and type")), "")
    bolsa = BOLSA.search(tipo)
    # "Scientific Research" também tem psicólogos com contrato. Nos contratos, vale a
    # regra comum: só entram os que o título ou a categoria dizem que são de investigação.
    if not bolsa and not INVESTIGADOR.search(f"{titulo} {oferta['category']}"):
        return None
    datas = achar_datas_em_ingles(fecho)
    if not datas and not SEM_DATA.search(fecho):
        print(f"AVISO: {FONTE}: sem prazo legível ({fecho[:60]!r}): {titulo[:100]}",
              file=sys.stderr)
        return None
    prazo = datas[-1] if datas else ""  # "até ser preenchida" não tem data
    if prazo and prazo < hoje:
        return None
    area = AREA.search(limpar(BeautifulSoup(html, "html.parser").get_text(" ")))
    nivel = campos.get("required education level", "")
    return {
        "id": f"champalimaud-{oferta['id']}",
        "titulo": titulo,
        "instituicao": FONTE,
        "unidade": "",
        "cidade": "Lisboa",
        "vinculo": "bolsa" if bolsa else "contrato" if "contract" in tipo.lower()
                   else "a confirmar",
        "area": area[1] if area else "a confirmar",
        "grau_exigido": next((grau for grau, padrao in GRAUS
                              if re.search(padrao, nivel, re.I)), "desconhecido"),
        "data_abertura": achar_datas_em_ingles(oferta["date"])[0],
        "prazo": prazo,
        "link_oficial": oferta["url"],
        "fonte": FONTE,
        "primeira_vez_visto": hoje,
        "ultima_vez_visto": hoje,
    }


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    vagas = []
    with cliente or criar_cliente() as cliente:
        resposta = cliente.post(
            LISTA, content=json.dumps({"pager": BLOCOS, "areas": [], "lang": "en"}),
            headers={"content-type": "application/x-www-form-urlencoded"})
        resposta.raise_for_status()
        for oferta in ler_lista(resposta.json(), hoje):
            time.sleep(pausa)
            pagina = cliente.get(oferta["url"])
            pagina.raise_for_status()
            vaga = montar_vaga(oferta, pagina.text, hoje)
            if vaga:
                vagas.append(vaga)
    return vagas
