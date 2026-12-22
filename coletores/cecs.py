"""Coletor do Centro de Estudos de Comunicação e Sociedade (CECS, U.Minho).

O site é feito em WordPress, que oferece as notícias já organizadas em JSON.
As vagas saem entre as notícias de investigação, em frases como "Encontra-se
aberto, até 20 de janeiro, um concurso de bolsa de investigação...".
"""

import re
import time
from datetime import date, timedelta

from bs4 import BeautifulSoup

from coletores.comum import MESES, PAUSA_SEGUNDOS, criar_cliente, limpar

ENDERECO = "https://www.cecs.uminho.pt/wp-json/wp/v2/posts"
CATEGORIA_INVESTIGACAO = 15
FONTE = "CECS"
ACEITA_ZERO = True  # um centro só: há semanas sem vagas abertas

ABERTURA = re.compile(r"Encontram?-se abert[oa]s?", re.I)
BOLSA = re.compile(r"\bbolsas? (?!de interessados)", re.I)
CONTRATO = re.compile(r"investigador|contrata|bolsa de interessados", re.I)
# "até 20 de janeiro", "até 3 de fevereiro de 2026", "entre 2 e 22 de setembro"
PRAZO = re.compile(r"\b(?:até|e) (\d{1,2}) de ([a-zç]+)(?: de (\d{4}))?", re.I)
AREA = re.compile(
    r"áreas? científicas?:? (?:(?:de|da|do) )?(.+?)"
    r"(?:,? no âmbito|\s*\. |\s*\.$| Os editais| Documentos:| \[|$)", re.I)
DIAS_SEM_PRAZO = 30


def ler_prazo(texto, publicada):
    """Quando o ano não vem escrito, é o primeiro dia com essa data depois da publicação."""
    achado = PRAZO.search(texto)
    if not achado or achado.group(2).lower()[:3] not in MESES:
        return ""
    dia, mes, ano = achado.groups()
    mes = MESES.index(mes.lower()[:3]) + 1
    if ano:
        return date(int(ano), mes, int(dia)).isoformat()
    prazo = date(publicada.year, mes, int(dia))
    if prazo < publicada:
        prazo = date(publicada.year + 1, mes, int(dia))
    return prazo.isoformat()


def ler_noticias(noticias, hoje):
    vagas = []
    for noticia in noticias:
        titulo = limpar(BeautifulSoup(noticia["title"]["rendered"], "html.parser").text)
        texto = limpar(BeautifulSoup(noticia["content"]["rendered"], "html.parser").text)
        abertura = ABERTURA.search(texto)
        anuncio = f"{titulo} {texto}"
        if not abertura or not (BOLSA.search(anuncio) or CONTRATO.search(anuncio)):
            continue
        publicada = date.fromisoformat(noticia["date"][:10])
        prazo = ler_prazo(texto[abertura.end():], publicada)
        # Sem prazo legível, a vaga fica com o prazo vazio, mas não para sempre.
        limite = prazo or (publicada + timedelta(days=DIAS_SEM_PRAZO)).isoformat()
        if limite < hoje:
            continue
        area = AREA.search(texto)
        vagas.append({
            "id": f"cecs-{noticia['id']}",
            "titulo": titulo,
            "instituicao": "Universidade do Minho",
            "unidade": "Centro de Estudos de Comunicação e Sociedade",
            "cidade": "Braga",
            "vinculo": "bolsa" if BOLSA.search(anuncio) else "contrato",
            "area": limpar(area.group(1)) if area else "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": publicada.isoformat(),
            "prazo": prazo,
            "link_oficial": noticia["link"],
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(ENDERECO, params={
            "categories": CATEGORIA_INVESTIGACAO, "per_page": 50,
            "_fields": "id,date,link,title,content"})
        resposta.raise_for_status()
        time.sleep(pausa)
    noticias = resposta.json()
    if not noticias:
        raise ValueError("CECS: nenhuma notícia de investigação. Verificar o site.")
    return ler_noticias(noticias, hoje)
