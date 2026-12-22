"""Coletores de seis centros de investigação da Universidade do Minho.

As bolsas não passam pelo portal da universidade: cada centro publica as suas,
com o seu próprio site. O que muda entre eles é só a função que lê a página.
"""

import json
import re
import sys
import time
from dataclasses import dataclass
from datetime import date
from typing import Callable
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import (
    MESES_EM_INGLES, PAUSA_SEGUNDOS, achar_datas_em_ingles, criar_cliente, ler_data, limpar,
    pagina_inesperada)
from limpeza import CONTRATO_DO_MINHO

BOLSA = re.compile(r"\bbolsas?\b(?! de interessados)|fellowship|research grant", re.I)
CONTRATO = re.compile(r"contrata|investigador|assistente de investigação|bolsa de interessados|researcher|recrutamento", re.I)
TECNICO = re.compile(r"técnic[oa]\b|technician", re.I)
DATA = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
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
    html = baixar("https://algoritmi.uminho.pt/open-positions/")
    pagina = ler_html(html)
    nomes = [limpar(aba.text) for aba in pagina.select(".elementor-tab-desktop-title")]
    abas = pagina.select(".elementor-tabs-content-wrapper > .elementor-tab-content")
    if nomes[:2] != ["Open", "Closed"] or len(abas) < 2:
        raise pagina_inesperada("Algoritmi", html)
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
    html = baixar(endereco)
    anuncios = ler_html(html).select("a[href^='/opportunities/']")
    if not anuncios:
        raise pagina_inesperada("Lab2PT", html)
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
    html = baixar("https://cbma.uminho.pt/opportunities/")
    pagina = ler_html(html)
    anuncios = [a for a in pagina.select(".post-table-column-2") if a.select_one(".t-entry-title a")]
    if not anuncios:
        raise pagina_inesperada("CBMA", html)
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
    html = baixar(endereco)
    blocos = [b for b in ler_html(html).select(".views-row") if b.select_one("a[href]")]
    if not blocos:
        raise pagina_inesperada("CIPsi", html)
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


JUSGOV_BOLSA = re.compile(
    r"atribuição de \d+ \(\w+\) (bolsas? de .+?)"
    r"(?:, (?:com o apoio|apoiad|financiad)|, do Centro|\.(?: |$)|$)", re.I)
JUSGOV_PRAZO = re.compile(
    r"(?:prazo de candidatura|data limite)[^:]*: ?(\d{1,2} de \w+ de \d{4})", re.I)


def ler_jusgov(baixar, hoje):
    endereco = "https://www.jusgov.uminho.pt/centre/vacancies/"
    html = baixar(endereco)
    pagina = ler_html(html)
    passadas = pagina.find(string=re.compile("Past Opportunities"))
    if not pagina.find(string=re.compile("Current Opportunities")) or not passadas:
        raise pagina_inesperada("JusGov", html)
    # As vagas atuais são as caixas que vêm antes do título "Past Opportunities".
    for caixa in reversed(passadas.find_all_previous(class_="content-box-column")):
        nome = limpar(caixa.select_one(".content-box-heading").text)
        texto = limpar(caixa.select_one(".content-container").get_text(" "))
        prazo = JUSGOV_PRAZO.search(texto)
        prazo = ler_data(prazo[1]) if prazo else next(
            iter(achar_datas_em_ingles(texto.partition("Deadline")[2])), "")
        if not prazo:
            print(f"AVISO: JusGov: vaga sem prazo legível: {nome[:100]}", file=sys.stderr)
            continue
        bolsa = JUSGOV_BOLSA.search(texto)
        referencia = re.search(r"Refer(?:ência|ence): ?(\S+(?: ?\(\d+\))?)", texto)
        referencia = referencia[1].replace(" ", "") if referencia else ""
        area = re.search(r"Doutoramento em (.+?)(?: ou d|[,–.])", texto)
        edital = next((a["href"] for a in caixa.select(".content-container a[href]")
                       if "jusgov.uminho.pt" in a["href"]), endereco)
        yield {
            "chave": re.sub(r"[^a-z0-9]+", "-", (referencia or nome).lower()).strip("-"),
            "titulo": (bolsa[1] if bolsa else nome) + (
                f" (Ref. {referencia})" if referencia else ""),
            "link_oficial": edital, "prazo": prazo, "area": area[1].strip() if area else "",
        }


ICVS_PRAZO = re.compile(r"submission of the applications, namely(.{5,40})"
                        r"|(?:Dates for application|Applications): ?(.{5,60})", re.I)
# "ICVS/EMED announces the award of 1 (one) Research Fellowship..." fica sem o começo.
ICVS_COMECO = re.compile(
    r"^.*?(?:award of|looking for|opening of a|recruitment of an?) (?:\d+ \(\w+\) )?", re.I)


def ler_icvs(baixar, hoje):
    endereco = "https://icvs.uminho.pt/wp-json/wp/v2/job?per_page=20"
    anuncios = json.loads(baixar(endereco))
    if not anuncios:
        raise ValueError("ICVS: a lista veio vazia. Verificar o site.")
    for anuncio in anuncios:
        resumo, texto = (limpar(ler_html(anuncio[campo]["rendered"]).get_text(" "))
                         for campo in ("excerpt", "content"))
        achado = ICVS_PRAZO.search(f"{texto} {resumo}")
        datas = achar_datas_em_ingles(achado[1] or achado[2]) if achado else []
        titulo, _, referencia = resumo.partition(" | Ref. ")
        titulo = re.split(r"\. |, within", ICVS_COMECO.sub("", titulo))[0].strip()
        titulo = titulo[:1].upper() + titulo[1:]
        if not datas:
            # Vários anúncios antigos não têm prazo. Só os recentes merecem aviso.
            if (date.fromisoformat(hoje) - date.fromisoformat(anuncio["date"][:10])).days < 45:
                print(f"AVISO: ICVS: vaga sem prazo legível: {titulo[:100]}", file=sys.stderr)
            continue
        contrato = CONTRATO_DO_MINHO.search(texto)
        referencia = referencia or (contrato.group() if contrato else "")
        area = re.search(
            r"scientific area(?: of|:) (.+?)(?:,| Project:| Dates| City:|\.)", texto, re.I)
        grau = re.search(r"\bfor (master|bachelor)|(doctoral researcher)", titulo, re.I)
        yield {
            "chave": str(anuncio["id"]),
            "titulo": f"{titulo} (Ref. {referencia})" if referencia else titulo,
            "link_oficial": anuncio["link"],
            "data_abertura": anuncio["date"][:10],
            "prazo": datas[-1],
            "area": area[1] if area else "",
            "grau_exigido": {"master": "mestrado", "bachelor": "licenciatura"}.get(
                (grau[1] or "").lower(), "doutoramento") if grau else "desconhecido",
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
            "id": f"{self.prefixo}-" + (
                anuncio.get("chave") or anuncio["link_oficial"].rstrip("/").split("/")[-1]),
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
JUSGOV = Centro(
    "JusGov", "jusgov", "Centro de Investigação em Justiça e Governação", ler_jusgov)
ICVS = Centro(
    "ICVS", "icvs", "Instituto de Investigação em Ciências da Vida e Saúde", ler_icvs)
