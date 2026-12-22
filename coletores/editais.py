"""Leitura de editais em PDF: o texto, o período de candidatura e a área.

Os editais trazem os nomes do júri. Quem usa este arquivo lê o PDF na memória, tira só
o que precisa e não guarda o texto.
"""

import io
import re
from datetime import date, timedelta

from pypdf import PdfReader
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
AREA = re.compile(r"Área Científica:? ?(.+?)\.? (?:\d+\. ?)?Requisitos de admissão", re.I)


def ler_pdf(conteudo):
    """Junta o texto das páginas e as palavras cortadas no fim da linha ("Politéc- nica").

    Um PDF estragado, protegido ou digitalizado como imagem devolve texto vazio: quem
    chamou avisa que falta o prazo, e as outras vagas continuam.
    """
    try:
        paginas = PdfReader(io.BytesIO(conteudo)).pages
        texto = limpar(" ".join(pagina.extract_text() or "" for pagina in paginas))
    except (PyPdfError, DependencyError):
        return ""
    return re.sub(r"(?<=[a-zà-ú])- (?=[a-zà-ú])", "", texto)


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


def achar_area(texto):
    encontrada = AREA.search(texto)
    return encontrada[1] if encontrada and len(encontrada[1]) < 200 else "a confirmar"
