"""Leitura de editais em PDF: o texto, o período de candidatura e a área.

Os editais trazem os nomes do júri. Quem usa este arquivo lê o PDF na memória, tira só
o que precisa e não guarda o texto.
"""

import io
import re
import sys
import time
from datetime import date, timedelta
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup
from pypdf import PdfReader
from pypdf.constants import UserAccessPermissions
from pypdf.errors import DependencyError, PyPdfError

from coletores.comum import ler_data, limpar

MES = ("(?:janeiro|fevereiro|março|abril|maio|junho|julho|agosto|setembro|outubro"
       "|novembro|dezembro)")
# Alguns PDF devolvem "20 / 1 1 /202 6". Por isso o prazo é procurado sem nenhum espaço:
# "abertonoperíodode10diasúteis,de20/11/2026a04/12/2026".
PERIODO = re.compile(
    r"abertono(?:período|prazo)(?:entre|de)(?:\d+(?:\(\w+\))?diasúteis,?(?:de)?)?"
    rf"(\d{{1,2}}/\d{{1,2}}/\d{{4}}|\d{{1,2}}(?:de{MES})?(?:de\d{{4}})?)"
    rf"[ae](\d{{1,2}}/\d{{1,2}}/\d{{4}}|\d{{1,2}}de{MES}de\d{{4}})", re.I)
# "prazo de 10 (dez) dias úteis, a contar da publicação", também sem espaços.
POR_EXTENSO = {"dez": 10, "quinze": 15, "vinte": 20, "trinta": 30}
DIAS_UTEIS = re.compile(
    rf"prazode(\d+|{'|'.join(POR_EXTENSO)})(?:\(\w+\))?diasúteis,?(?:acontar|contad)(.{{0,110}})")
# Cabeçalho dos atos do Diário: "Edital n.º 1539/2026 03-12-2026 N.º 234 2.ª série".
PUBLICACAO = re.compile(r"(\d{2})-(\d{2})-(\d{4})n\.?º\d+2\.?ªsérie", re.I)
# A área vem anunciada e acaba onde começa o assunto seguinte, que muda de site para site.
AREA = re.compile(
    r"(?:Área Científica|Scientific Area(?:\(s\)|s)?)(?! d[oa] ):? ?(?:de )?(.+?)[ .]*"
    r"(?:\d+\. ?)?(?:Requisitos de admissão|Destinatários|Orientador|Fellowship recipients)", re.I)
# "Área Científica Genérica: Geografia Área Científica Específica: Climatologia" (IGOT)
SUBTITULO = re.compile(r"(?:\s*Área Científica )?(?:Genérica|Específica): ?", re.I)
# As formas em que os editais dizem quem pode concorrer: "titular do grau de mestre",
# "Destinatários: Mestres em...", "1 .º - Licenciatura em..." e, no LNEC, "(BI LICENCIADO)".
GRAU = re.compile(
    r"(?:(?:titular|detentor)(?:a|es|as)? d[oe] grau (?:académico )?de |\(BI |Destinatários ?: "
    r"|\d ?\.º - |\bou (?:de )?)(licenciad|licenciatura|mestr|doutorad|doutoramento|doutor\b)", re.I)
GRAUS = {"l": "licenciatura", "m": "mestrado", "d": "doutoramento"}
# Papéis que ficam ao lado do edital e trazem nomes: não os abrimos.
OUTROS_PAPEIS = re.compile(r"\bat[ao]s?\b|lista|júri|juri|resultado|formul|minuta|declara", re.I)


def juntar_palavras(texto):
    """Une as palavras cortadas no fim da linha: "Politéc- nica".

    Alguns PDF guardam "fi" e "fl" como uma letra só, e "científica" não seria encontrada.
    """
    texto = texto.replace("ﬁ", "fi").replace("ﬂ", "fl")
    return re.sub(r"(?<=[a-zà-ú])- (?=[a-zà-ú])", "", limpar(texto))


def ler_paginas(conteudo):
    """Devolve o texto de cada página.

    Um PDF estragado, com senha ou que não autoriza copiar o texto devolve uma lista
    vazia: quem chamou avisa que falta o prazo, e as outras vagas continuam.
    """
    try:
        leitor = PdfReader(io.BytesIO(conteudo))
        permissoes = leitor.user_access_permissions  # None se não houver restrições
        if permissoes is not None and not permissoes & UserAccessPermissions.EXTRACT:
            return []
        return [juntar_palavras(pagina.extract_text() or "") for pagina in leitor.pages]
    except (PyPdfError, DependencyError):
        return []


def ler_pdf(conteudo):
    return juntar_palavras(" ".join(ler_paginas(conteudo)))


def ler_dia(texto):
    if "/" in texto:
        dia, mes, ano = texto.split("/")
        return date(int(ano), int(mes), int(dia)).isoformat()
    # Separar em cada "de" partiria "dezembro" ao meio.
    dia, mes, ano = re.fullmatch(rf"(\d+)de({MES})de(\d{{4}})", texto).groups()
    return ler_data(f"{dia} {mes} {ano}")


def achar_periodo(texto):
    """Devolve (abertura, prazo), ou None se o edital não o disser de forma clara."""
    encontrado = PERIODO.search(re.sub(r"\s", "", texto).lower())
    if not encontrado:
        return None
    inicio, fim = encontrado.groups()
    if "/" in inicio or re.search(r"\d{4}$", inicio):
        return ler_dia(inicio), ler_dia(fim)
    # "21 de setembro a 2 de outubro de 2026": o que falta no início vem do fim
    dia, mes, ano = re.fullmatch(rf"(\d+)de({MES})de(\d{{4}})", fim).groups()
    prazo = ler_dia(fim)
    if "de" not in inicio:
        inicio += f"de{mes}"
    abertura = ler_dia(f"{inicio}de{ano}")
    if abertura > prazo:  # abriu no fim do ano anterior
        abertura = ler_dia(f"{inicio}de{int(ano) - 1}")
    return abertura, prazo


def domingo_de_pascoa(ano):
    """Fórmula de Gauss na versão de Meeus: a Páscoa muda de dia todos os anos."""
    a, b, c = ano % 19, ano // 100, ano % 100
    d = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    e = (32 + 2 * (b % 4) + 2 * (c // 4) - d - c % 4) % 7
    f = d + e - 7 * ((a + 11 * d + 22 * e) // 451) + 114
    return date(ano, f // 31, f % 31 + 1)


def feriados(ano):
    """Só os nacionais. Um feriado municipal daria mais um dia, e nunca um a menos."""
    fixos = [(1, 1), (4, 25), (5, 1), (6, 10), (8, 15), (10, 5), (11, 1), (12, 1), (12, 8),
             (12, 25)]
    pascoa = domingo_de_pascoa(ano)
    return ({date(ano, mes, dia) for mes, dia in fixos}
            | {pascoa - timedelta(days=2), pascoa + timedelta(days=60)})  # e Corpo de Deus


def somar_dias_uteis(publicacao, dias):
    """Conta a partir do dia seguinte ao da publicação, como mandam os editais."""
    dia = date.fromisoformat(publicacao)
    while dias:
        dia += timedelta(days=1)
        if dia.weekday() < 5 and dia not in feriados(dia.year):
            dias -= 1
    return dia.isoformat()


def achar_publicacao(texto):
    """Devolve o dia em que o ato saiu no Diário da República, ou None."""
    encontrada = PUBLICACAO.search(re.sub(r"\s", "", texto))
    if not encontrada:
        return None
    dia, mes, ano = encontrada.groups()
    return f"{ano}-{mes}-{dia}"


def achar_dias_uteis(texto):
    """Devolve quantos dias úteis dura o concurso, contados da publicação no Diário.

    Quando a contagem começa noutro lado (a Bolsa de Emprego Público, por exemplo), não
    sabemos o dia, e a resposta é None.
    """
    for dias, desde in DIAS_UTEIS.findall(re.sub(r"\s", "", texto).lower()):
        if "publicação" in desde and "bolsadeemprego" not in desde and "bep" not in desde:
            return POR_EXTENSO.get(dias) or int(dias)
    return None


def achar_area(texto):
    encontrada = AREA.search(texto)
    if not encontrada or len(encontrada[1]) >= 200:
        return "a confirmar"
    return SUBTITULO.sub("; ", encontrada[1]).strip("; ")


def achar_grau(texto):
    """Devolve o grau mais baixo que o edital aceita: "Mestres em... ou Licenciados em..."."""
    # O "ou" só conta depois de um anúncio claro, e perto dele: mais longe já é outro assunto.
    primeiro = next((m for m in GRAU.finditer(texto) if not m[0].lower().startswith("ou ")), None)
    if not primeiro:
        return "desconhecido"
    trecho = texto[primeiro.start():primeiro.start() + 700]
    letras = {m[1][0].lower() for m in GRAU.finditer(trecho)}
    return next(GRAUS[letra] for letra in "lmd" if letra in letras)


def ler_anuncio(resposta):
    """Devolve (texto, link do edital), seja a resposta um PDF ou uma página."""
    if resposta.content.startswith(b"%PDF"):
        return ler_pdf(resposta.content), None
    pagina = BeautifulSoup(resposta.text, "html.parser")
    editais = [link["href"] for link in pagina.select("a[href*='.pdf']")
               if not OUTROS_PAPEIS.search(link["href"].rsplit("/", 1)[-1] + " " + link.text)]
    return limpar(pagina.get_text(" ")), editais[0] if editais else None


def falta_algo(vaga):
    return vaga["area"] == "a confirmar" or vaga["grau_exigido"] == "desconhecido"


def completar(vagas, cliente, pausa, abrir_edital=False):
    """Procura no anúncio de cada vaga a área e o grau que a lista não mostra.

    Com `abrir_edital`, se a página não disser tudo, lê também o PDF ligado a ela.
    Uma falha aqui não perde a vaga: fica "a confirmar", com aviso.
    """
    for vaga in vagas:
        if not falta_algo(vaga):
            continue
        endereco = vaga["link_oficial"]
        try:
            for _ in range(2 if abrir_edital else 1):
                time.sleep(pausa)
                resposta = cliente.get(endereco)
                resposta.raise_for_status()
                texto, edital = ler_anuncio(resposta)
                if vaga["area"] == "a confirmar":
                    vaga["area"] = achar_area(texto)
                if vaga["grau_exigido"] == "desconhecido":
                    vaga["grau_exigido"] = achar_grau(texto)
                if not edital or not falta_algo(vaga):
                    break
                endereco = urljoin(endereco, edital)
        except httpx.HTTPError as erro:
            print(f"AVISO: {vaga['fonte']}: não consegui abrir o anúncio de "
                  f"{vaga['titulo'][:80]}: {type(erro).__name__}", file=sys.stderr)
    return vagas
