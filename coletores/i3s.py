"""Coletor do i3S (Porto), que reúne o IBMC, o INEB e o Ipatimup."""

import re
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import (
    DE_INVESTIGACAO, PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada)

ENDERECO = "https://www.i3s.up.pt/job-opportunities"
FONTE = "i3S"
ACEITA_ZERO = False
INSTITUTOS = [("Ipatimup", "Molecular Pathology"), ("IBMC", "Molecular and Cell Biology"),
              ("INEB", "Biomedical Engineering|Engenharia Biomédica")]


def ler_dia(texto):
    """"26.12.23" é 23 de dezembro de 2026: o ano vem primeiro."""
    ano, mes, dia = (int(parte) for parte in texto.split("."))
    return date(2000 + ano, mes, dia).isoformat()


def ler_lista(html, hoje):
    anuncios = BeautifulSoup(html, "html.parser").select(".job-box")
    if not anuncios:
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for anuncio in anuncios:
        campos = {}
        for rotulo in anuncio.select(".job-detail-label, .job-date span:first-child"):
            campos[limpar(rotulo.text).rstrip(": ")] = limpar(rotulo.find_next("span").text)
        abertura = ler_dia(campos["Submission Open"])
        prazo = ler_dia(campos["Submission Deadline"])
        titulo = limpar(anuncio.select_one(".job-title").text)
        bolsa = "Fellow" in limpar(anuncio.select_one(".job-detail-text").text)
        if not abertura <= hoje <= prazo or not (bolsa or DE_INVESTIGACAO.search(titulo)):
            continue
        titulo = titulo.split(" / ")[0]
        titulo = re.sub(r"^Bolsa Inv", "Bolsa de Inv",
                        titulo.capitalize() if titulo.isupper() else titulo)
        codigo = campos["Reference"]
        projeto = campos.get("Project", "")
        area = campos.get("Area", "").split(" - ")
        instituto = campos.get("Institution", "")
        vagas.append({
            "id": "i3s-" + re.sub(r"[^a-z0-9]+", "-", codigo.lower()).strip("-"),
            "titulo": f"{titulo}, projeto {projeto} (Ref. {codigo})",
            "instituicao": FONTE,
            "unidade": next((sigla for sigla, nome in INSTITUTOS
                             if re.search(nome, instituto)), ""),
            "cidade": "Porto",
            "vinculo": "bolsa" if bolsa else "contrato",
            # "Bioengineering - Bioengineering": a segunda parte só interessa se for outra
            "area": " - ".join(dict.fromkeys(filter(None, area))) or "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            # As ligações de cada vaga são códigos temporários; a página é estável.
            "link_oficial": ENDERECO,
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(ENDERECO)
        resposta.raise_for_status()
        return ler_lista(resposta.text, hoje)
