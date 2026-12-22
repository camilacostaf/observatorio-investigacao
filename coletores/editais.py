"""Leitura de editais em PDF: o texto, o período de candidatura e a área.

Os editais trazem os nomes do júri. Quem usa este arquivo lê o PDF na memória, tira só
o que precisa e não guarda o texto.
"""

import io
import re
from datetime import date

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


def achar_area(texto):
    encontrada = AREA.search(texto)
    return encontrada[1] if encontrada and len(encontrada[1]) < 200 else "a confirmar"
