"""Coletor da Universidade Politécnica de Lisboa: docentes e bolsas."""

import re
import sys
import time
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada

SITE = "https://www.upl.pt"
LISTAS = {
    "docência": "/servicos/recursos-humanos/recrutamento/pessoal-docente",
    "bolsa": "/id-inovacao/bolsas/bolsas-de-investigacao",
}
FONTE = "Universidade Politécnica de Lisboa"
ACEITA_ZERO = True  # as vagas encerradas continuam na lista e servem de conferência
PAGINAS = 2  # as mais recentes vêm primeiro; as páginas seguintes têm anos de idade

ESCOLAS = {
    "ISEL": "Instituto Superior de Engenharia de Lisboa",
    "ISCAL": "Instituto Superior de Contabilidade e Administração de Lisboa",
    "ESCS": "Escola Superior de Comunicação Social",
    "ESELx": "Escola Superior de Educação de Lisboa",
    "ESTeSL": "Escola Superior de Tecnologia da Saúde de Lisboa",
    "ESTC": "Escola Superior de Teatro e Cinema",
    "ESML": "Escola Superior de Música de Lisboa",
    "ESD": "Escola Superior de Dança",
}
AREA = re.compile(r"(?:áreas?(?: disciplinar(?:es)?| científicas?)?|Departamento) de (.+?)"
                  r"(?:, para o Departamento.*)?$", re.I)


def ler_lista(html, vinculo, hoje):
    """Devolve (vagas abertas, quantas não indicam prazo)."""
    vagas, sem_prazo = [], 0
    linhas = BeautifulSoup(html, "html.parser").select("td.views-field-title")
    if not linhas:
        raise pagina_inesperada(FONTE, html)
    for celula in linhas:
        def campo(nome):
            encontrado = celula.parent.select_one(f"td.views-field-field-{nome}")
            return limpar(encontrado.text) if encontrado else ""

        link = celula.select_one("a")
        titulo = limpar(link.text).rstrip(".")
        if not celula.parent.select_one("td.views-field-field-limite-de-candidatura-vaga"):
            raise pagina_inesperada(FONTE, html)
        limite = campo("limite-de-candidatura-vaga")
        if not limite:
            # Muitas só têm o júri nomeado e ainda não abriram. Não dá para saber quais.
            sem_prazo += 1
            continue
        dia, mes, ano = limite.split("-")
        prazo = f"{ano}-{mes}-{dia}"
        if prazo < hoje:
            continue
        codigo, sigla = campo("codigo-da-vaga"), campo("entidadesnoticia")
        no_titulo = AREA.search(titulo)
        vagas.append({
            "id": "upl-" + link["href"].rstrip("/").split("/")[-1],
            "titulo": f"{titulo} (Ref. {codigo})" if codigo else titulo,
            "instituicao": FONTE,
            "unidade": ESCOLAS.get(sigla, sigla),
            "cidade": "Amadora" if sigla == "ESTC" else "Lisboa",
            "vinculo": vinculo,
            "area": campo("areas-cientificas") or (no_titulo.group(1) if no_titulo
                                                   else "a confirmar"),
            "grau_exigido": "desconhecido",
            "data_abertura": "",
            "prazo": prazo,
            "link_oficial": urljoin(SITE, link["href"]),
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas, sem_prazo


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    vagas, sem_prazo = {}, 0
    with cliente or criar_cliente() as cliente:
        for vinculo, caminho in LISTAS.items():
            for numero in range(PAGINAS):
                resposta = cliente.get(SITE + caminho, params={"page": numero})
                resposta.raise_for_status()
                novas, faltam = ler_lista(resposta.text, vinculo, hoje)
                vagas |= {vaga["id"]: vaga for vaga in novas}
                sem_prazo += faltam
                time.sleep(pausa)
    if sem_prazo:
        print(f"{FONTE}: {sem_prazo} vagas sem prazo ficaram de fora.", file=sys.stderr)
    return list(vagas.values())
