"""Coletores de quatro centros de investigação da Universidade do Minho.

As bolsas não passam pelo portal da universidade: cada centro publica as suas,
com o seu próprio site. O que muda entre eles é só a função que lê a página.
"""

import re
import time
from dataclasses import dataclass
from datetime import date
from typing import Callable
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar

BOLSA = re.compile(r"\bbolsas?\b(?! de interessados)|fellowship|research grant", re.I)
CONTRATO = re.compile(r"contrata|investigador|assistente de investigação|bolsa de interessados|researcher|recrutamento", re.I)
TECNICO = re.compile(r"técnic[oa]\b", re.I)
DATA = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
MESES_EM_INGLES = ["jan", "feb", "mar", "apr", "may", "jun",
                   "jul", "aug", "sep", "oct", "nov", "dec"]
# "para Licenciado em Engenharia Informática ou áreas afins"
FORMACAO = re.compile(
    r"\bpara (licenciad|mestre|doutor)\w*(?:\(a\))?s? em (.+?)(?: ou (?:outras )?áreas? .+)?$", re.I)
GRAUS = {"licenciad": "licenciatura", "mestre": "mestrado", "doutor": "doutoramento"}


def ler_html(html):
    return BeautifulSoup(html, "html.parser")


def ler_datas(texto):
    return [date(int(a), int(m), int(d)).isoformat() for d, m, a in DATA.findall(texto)]


def ler_campo(pagina, nomes):
    """Texto do parágrafo depois de um rótulo em negrito, como "Área Científica:"."""
    for rotulo in pagina.select("p strong, p b"):
        nome = limpar(rotulo.text)
        if nome.strip(" :") in nomes:
            paragrafo = limpar(rotulo.find_parent("p").text)
            return paragrafo.partition(nome)[2].strip(" :.")
    return ""


def descobrir_vinculo(titulo):
    if BOLSA.search(titulo) and not re.search(r"bolsa de interessados", titulo, re.I):
        return "bolsa"
    return "contrato" if CONTRATO.search(titulo) else ""


# Cada função devolve um dicionário por anúncio aberto, só com o que a página informa.

def ler_algoritmi(baixar, hoje):
    pagina = ler_html(baixar("https://algoritmi.uminho.pt/open-positions/"))
    nomes = [limpar(aba.text) for aba in pagina.select(".elementor-tab-desktop-title")]
    abas = pagina.select(".elementor-tabs-content-wrapper > .elementor-tab-content")
    if nomes[:2] != ["Open", "Closed"] or len(abas) < 2:
        raise ValueError("Algoritmi: as listas Open e Closed mudaram. Verificar o site.")
    for cartao in abas[0].select(".news-card"):
        titulo = limpar(cartao.select_one(".news-title").text)
        abertura, prazo = ler_datas(cartao.select_one(".news-date").text)
        referencia = cartao.select_one(".positions-reference")
        referencia = limpar(referencia.text).partition(":")[2].strip() if referencia else ""
        formacao = FORMACAO.search(titulo)
        yield {
            "titulo": f"{titulo} (Ref. {referencia})" if referencia else titulo,
            "link_oficial": cartao.select_one("a[href*='/open_positions/']")["href"],
            "data_abertura": abertura,
            "prazo": prazo,
            "area": formacao.group(2) if formacao else "",
            "grau_exigido": GRAUS[formacao.group(1).lower()] if formacao else "desconhecido",
        }


def ler_lab2pt(baixar, hoje):
    endereco = "https://lab2pt.net/opportunities"
    anuncios = ler_html(baixar(endereco)).select("a[href^='/opportunities/']")
    if not anuncios:
        raise ValueError("Lab2PT: nenhum anúncio na página. Verificar o site.")
    for anuncio in anuncios:
        for imagem in anuncio.select("noscript"):
            imagem.decompose()
        textos = [limpar(t) for t in anuncio.stripped_strings if limpar(t) != "Oportunidades"]
        titulo, datas = textos[0], ler_datas(" ".join(textos[1:]))
        # Chamadas de artigos e os concursos da FCT não têm data de início e de fim.
        if len(datas) != 2 or datas[1] < hoje:
            continue
        link = urljoin(endereco, anuncio["href"])
        yield {
            "titulo": titulo, "link_oficial": link,
            "data_abertura": datas[0], "prazo": datas[1],
            "area": ler_campo(ler_html(baixar(link)), {"Área Científica", "Áreas Científicas"}),
        }


def ler_cbma(baixar, hoje):
    pagina = ler_html(baixar("https://cbma.uminho.pt/opportunities/"))
    anuncios = [a for a in pagina.select(".post-table-column-2") if a.select_one(".t-entry-title a")]
    if not anuncios:
        raise ValueError("CBMA: nenhum anúncio na página. Verificar o site.")
    for anuncio in anuncios:
        link = anuncio.select_one(".t-entry-title a")
        achado = re.search(r"until (\d{1,2})/([a-z]{3})\w*/(\d{4})", limpar(anuncio.text), re.I)
        if not achado:
            continue
        dia, mes, ano = achado.groups()
        prazo = date(int(ano), MESES_EM_INGLES.index(mes.lower()) + 1, int(dia)).isoformat()
        if prazo < hoje:
            continue
        yield {
            "titulo": limpar(link.text), "link_oficial": link["href"], "prazo": prazo,
            "area": ler_campo(ler_html(baixar(link["href"])),
                              {"Scientific Area", "Scientific area", "Scientific Areas"}),
        }


def ler_cipsi(baixar, hoje):
    endereco = "https://cipsi.uminho.pt/oportunidades"
    blocos = [b for b in ler_html(baixar(endereco)).select(".views-row") if b.select_one("a[href]")]
    if not blocos:
        raise ValueError("CIPsi: nenhum anúncio na página. Verificar o site.")
    for bloco in blocos:
        caminho = bloco.select_one("a[href]")["href"]
        situacao = limpar(next(bloco.stripped_strings))
        if situacao == "Concluído":
            continue
        if situacao != "Aberto":
            raise ValueError(f"CIPsi: situação desconhecida: {situacao!r}. Verificar o site.")
        # "Aberto" não basta: o centro demora a mudar a situação depois do prazo.
        textos = [limpar(t) for t in ler_html(baixar(urljoin(endereco, caminho))).stripped_strings]
        # A página traz, por esta ordem: situação, tipo de vaga e referência.
        tipo = textos[textos.index("Aberto") + 1]
        referencia = textos[textos.index("Referência do concurso:") + 1]
        anuncio = " ".join(textos)
        periodo = re.search(r"período de .{1,30}? a (\d{1,2} de \w+ de \d{4})", anuncio)
        area = re.search(r"área científica de (.+?)(?:,|\.| no âmbito)", anuncio)
        if not periodo:
            raise ValueError(f"CIPsi: {caminho} sem período legível. Verificar o site.")
        yield {
            # A descrição traz o nome do investigador responsável, por isso não a guardamos.
            "titulo": f"{tipo} (Ref. {referencia})",
            "link_oficial": urljoin(endereco, caminho),
            "prazo": ler_data(periodo.group(1)),
            "area": area.group(1) if area else "",
        }


@dataclass(frozen=True)
class Centro:
    FONTE: str
    prefixo: str
    unidade: str
    ler: Callable
    ACEITA_ZERO = True  # cada leitor confere se a página ainda tem a estrutura conhecida

    def coletar(self, hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
        hoje = hoje or date.today().isoformat()

        def baixar(endereco):
            resposta = cliente.get(endereco)
            resposta.raise_for_status()
            time.sleep(pausa)
            return resposta.text

        with cliente or criar_cliente() as cliente:
            return [self.completar(a, hoje) for a in self.ler(baixar, hoje) if self.serve(a, hoje)]

    def serve(self, anuncio, hoje):
        """Só vagas de investigação que já abriram e ainda não terminaram."""
        return (bool(descobrir_vinculo(anuncio["titulo"]))
                and not TECNICO.search(anuncio["titulo"])
                and anuncio.get("data_abertura", "") <= hoje <= anuncio["prazo"])

    def completar(self, anuncio, hoje):
        return {
            "id": f"{self.prefixo}-{anuncio['link_oficial'].rstrip('/').split('/')[-1]}",
            "titulo": anuncio["titulo"],
            "instituicao": "Universidade do Minho",
            "unidade": self.unidade,
            "cidade": "",
            "vinculo": descobrir_vinculo(anuncio["titulo"]),
            "area": anuncio.get("area") or "a confirmar",
            "grau_exigido": anuncio.get("grau_exigido", "desconhecido"),
            "data_abertura": anuncio.get("data_abertura", ""),
            "prazo": anuncio["prazo"],
            "link_oficial": anuncio["link_oficial"],
            "fonte": self.FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        }


ALGORITMI = Centro("Centro Algoritmi", "algoritmi", "Centro Algoritmi", ler_algoritmi)
LAB2PT = Centro(
    "Lab2PT", "lab2pt", "Laboratório de Paisagens, Património e Território", ler_lab2pt)
CBMA = Centro("CBMA", "cbma", "Centro de Biologia Molecular e Ambiental", ler_cbma)
CIPSI = Centro("CIPsi", "cipsi", "Centro de Investigação em Psicologia", ler_cipsi)
