"""Coletor do Centro de Estudos Sociais (CES), da Universidade de Coimbra."""

import re
import sys
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import (
    DE_INVESTIGACAO, PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar, pagina_inesperada)

ENDERECO = "https://www.ces.uc.pt/pt/agenda-noticias/emprego-bolsas-estagios"
FONTE = "CES"
ACEITA_ZERO = True  # sem concursos, fica só o texto de apresentação

BOLSA = re.compile(r"\bbolsas?\b|studentship|fellowship|-BI[ICPD]*\b", re.I)
REFERENCIA = re.compile(r"CES/\d+/\d{4}[-\w]*")
PROJETO = re.compile(r"(?:project|projeto) [\"“«]([^\"”»\[]+)", re.I)
PRAZO = re.compile(r"\d{1,2} de [a-zç]+ de \d{4}", re.I)


def ler_lista(html, hoje):
    pagina = BeautifulSoup(html, "html.parser").select_one("#ces-content")
    anuncios = pagina.select(".opportunities-item") if pagina else []
    if not anuncios and "editais de ofertas de emprego" not in (pagina.text if pagina else ""):
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for anuncio in anuncios:
        titulo = limpar(anuncio.select_one(".opportunities-title").text)
        # A descrição tem o nome de quem coordena: tiramos dela só a referência e o projeto.
        descricao = limpar(anuncio.select_one(".opportunities-description").text)
        referencia, projeto = REFERENCIA.search(descricao), PROJETO.search(descricao)
        bolsa = BOLSA.search(f"{titulo} {referencia[0] if referencia else ''}")
        if not bolsa and not DE_INVESTIGACAO.search(titulo):
            continue
        prazo = PRAZO.search(anuncio.select_one(".opportunities-deadline").text)
        if not prazo:
            print(f"AVISO: {FONTE}: vaga sem prazo legível: {titulo[:100]}", file=sys.stderr)
            continue
        prazo = ler_data(prazo[0])
        if prazo < hoje:
            continue
        if projeto:
            titulo += f", projeto {limpar(projeto[1])}"
        link = anuncio.select_one("a.opportunities-button")["href"]
        vagas.append({
            "id": "ces-" + re.search(r"id=(\d+)", link)[1],
            "titulo": f"{titulo} (Ref. {referencia[0]})" if referencia else titulo,
            "instituicao": "Universidade de Coimbra",
            "unidade": "Centro de Estudos Sociais",
            "cidade": "Coimbra",
            "vinculo": "bolsa" if bolsa else "contrato",
            # O anúncio não informa a área, então vale a do centro.
            "area": ("Ciências Sociais e Humanidades" if "Humanidades" in titulo
                     else "Ciências Sociais"),
            "grau_exigido": "desconhecido",
            "data_abertura": "",
            "prazo": prazo,
            "link_oficial": urljoin(ENDERECO, link),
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
