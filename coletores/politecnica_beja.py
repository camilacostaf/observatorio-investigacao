"""Coletor das bolsas da Universidade Politécnica de Beja.

A lista só mostra o título e a data em que o anúncio foi mexido. O prazo está no edital,
em PDF. Lemos o edital na memória e guardamos só unidade, área e datas: ele também traz
os nomes do júri, que não podem entrar nos nossos dados.
"""

import io
import re
import sys
import time
from datetime import date, timedelta
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from pypdf import PdfReader
from pypdf.errors import PyPdfError

from coletores.comum import criar_cliente, ler_data, limpar, pagina_inesperada

ENDERECO = ("https://www.ipbeja.pt/servicos/srh/Paginas/"
            "ProcedimentosConcursaisBolseiros.aspx")
FONTE = "Universidade Politécnica de Beja (bolsas)"
ACEITA_ZERO = True  # as bolsas antigas continuam na lista e servem de conferência
PAUSA = 10  # segundos, como pede o robots.txt

# Cada bolsa custa dois pedidos. Os concursos duram até um mês, então as que ninguém
# mexe há dois meses já venceram, e não vale a pena abrir.
DIAS_RECENTES = 60

DATA = r"(\d{1,2}/\d{1,2}/\d{4}|\d{1,2} de \w+ de \d{4})"
PERIODO = re.compile(rf"aberto no período de {DATA} a {DATA}", re.I)
UNIDADE = re.compile(r"UNIDADES?: ?(.+?) DATA ?\(")
AREA = re.compile(r"Área Científica: ?(.+?) Requisitos de admissão", re.I)
TITULO = re.compile(r"(Bolsa .+?) ?\(Projeto [\"“]?(.+?)[\"”]? ?\) - (Despacho .+)", re.I)


def ler_dia(texto):
    if "/" not in texto:
        return ler_data(texto)
    dia, mes, ano = texto.split("/")
    return date(int(ano), int(mes), int(dia)).isoformat()


def ler_lista(html, hoje):
    """Devolve (número, título, link) das bolsas mexidas há pouco tempo."""
    links = BeautifulSoup(html, "html.parser").select("a[href*='DispForm.aspx?ID=']")
    limite = (date.fromisoformat(hoje) - timedelta(days=DIAS_RECENTES)).isoformat()
    recentes, datas = [], 0
    for link in links:
        titulo = limpar(link.text)
        linha = link.find_parent("tr")
        while linha and not re.search(r"\d{2}-\d{2}-\d{4}", linha.text):
            linha = linha.find_parent("tr")
        if not linha or len(linha.select("a[href*='DispForm.aspx?ID=']")) != 1:
            continue
        datas += 1
        dia, mes, ano = re.search(r"(\d{2})-(\d{2})-(\d{4})", linha.text).groups()
        if f"{ano}-{mes}-{dia}" >= limite and titulo.lower().startswith("bolsa"):
            numero = re.search(r"ID=(\d+)", link["href"])[1]
            recentes.append((numero, titulo, urljoin(ENDERECO, link["href"])))
    if not datas:
        raise pagina_inesperada(FONTE, html)
    return recentes


def achar_edital(html, endereco):
    anexos = BeautifulSoup(html, "html.parser").select("a[href*='/Attachments/']")
    for anexo in anexos:
        if re.search(r"/[^/]*edital[^/]*\.pdf$", anexo["href"], re.I):
            return urljoin(endereco, anexo["href"])
    return ""


def ler_pdf(conteudo):
    """Junta o texto das páginas e as palavras cortadas no fim da linha ("Politéc- nica")."""
    paginas = PdfReader(io.BytesIO(conteudo)).pages
    texto = limpar(" ".join(pagina.extract_text() or "" for pagina in paginas))
    return re.sub(r"(?<=[a-zà-ú])- (?=[a-zà-ú])", "", texto)


def montar_vaga(numero, titulo, link, texto, hoje):
    """Devolve None se o edital não disser o período ou se a bolsa não estiver aberta."""
    periodo = PERIODO.search(texto)
    if not periodo:
        print(f"AVISO: {FONTE}: edital sem prazo legível: {titulo[:100]}", file=sys.stderr)
        return None
    abertura, prazo = map(ler_dia, periodo.groups())
    if not abertura <= hoje <= prazo:
        return None
    unidade, area, partes = UNIDADE.search(texto), AREA.search(texto), TITULO.match(titulo)
    return {
        "id": f"upbeja-{numero}",
        "titulo": f"{partes[1]}, projeto {partes[2]} (Ref. {partes[3]})" if partes else titulo,
        "instituicao": "Universidade Politécnica de Beja",
        "unidade": unidade[1] if unidade else "",
        "cidade": "Beja",
        "vinculo": "bolsa",
        "area": area[1] if area else "a confirmar",
        "grau_exigido": "desconhecido",
        "data_abertura": abertura,
        "prazo": prazo,
        "link_oficial": link,
        "fonte": FONTE,
        "primeira_vez_visto": hoje,
        "ultima_vez_visto": hoje,
    }


def coletar(hoje=None, cliente=None, pausa=PAUSA):
    hoje = hoje or date.today().isoformat()
    vagas = []
    with cliente or criar_cliente() as cliente:
        def baixar(endereco):
            resposta = cliente.get(endereco)
            resposta.raise_for_status()
            return resposta

        for numero, titulo, link in ler_lista(baixar(ENDERECO).text, hoje):
            time.sleep(pausa)
            edital = achar_edital(baixar(link).text, link)
            texto = ""
            if edital:
                time.sleep(pausa)
                try:
                    texto = ler_pdf(baixar(edital).content)
                except PyPdfError:
                    pass  # sem texto, montar_vaga avisa que falta o prazo
            vaga = montar_vaga(numero, titulo, link, texto, hoje)
            if vaga:
                vagas.append(vaga)
    return vagas
