"""Coletor do Instituto de História Contemporânea (IHC, NOVA FCSH)."""

import re
import time
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar

ENDERECO = "https://ihc.fcsh.unl.pt/oportunidades/"
FONTE = "IHC"
ACEITA_ZERO = True  # é um centro só: passa meses sem vagas abertas

# "Prazo: 30 Outubro 2026" ou "Prazo (IHC): 1 Junho 2026"
PRAZO = re.compile(r"Prazo[^:]*: (\d{1,2} (?:de )?\w+ (?:de )?\d{4})")


def descobrir_vinculo(titulo):
    if re.search(r"\bbolsas?\b", titulo, re.I):
        return "bolsa"
    if re.search(r"\bcontratos?\b|investigador", titulo, re.I):
        return "contrato"
    return "a confirmar"


def ler_lista(html, hoje):
    """O site deixa as vagas vencidas na lista. Só as que ainda têm prazo interessam."""
    pagina = BeautifulSoup(html, "html.parser")
    if not pagina.select_one("article.myportfolio-container"):
        raise ValueError("IHC: a lista de oportunidades mudou. Verificar o site.")
    vagas = []
    for item in pagina.select("li.eg-oportunidades-wrapper"):
        link = item.select_one(".eg-oportunidades-content a")
        titulo = limpar(link.text)
        prazo = PRAZO.search(limpar(item.text))
        if not prazo:
            raise ValueError(f"IHC: vaga sem prazo legível: {titulo}")
        prazo = ler_data(prazo.group(1))
        if prazo < hoje:
            continue
        vagas.append({
            "id": "ihc-" + link["href"].rstrip("/").split("/")[-1],
            "titulo": titulo,
            "instituicao": "Universidade Nova de Lisboa",
            "unidade": "Instituto de História Contemporânea",
            "cidade": "",
            "vinculo": descobrir_vinculo(titulo),
            "area": "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": "",
            "prazo": prazo,
            "link_oficial": link["href"],
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def ler_campo(html, nome):
    """Lê o texto que vem depois de um rótulo em negrito, como "Área Científica:"."""
    for rotulo in BeautifulSoup(html, "html.parser").select("strong"):
        if limpar(rotulo.text) == f"{nome}:":
            return limpar(str(rotulo.next_sibling or ""))
    return ""


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()

    def baixar(endereco):
        resposta = cliente.get(endereco)
        resposta.raise_for_status()
        time.sleep(pausa)
        return resposta.text

    with cliente or criar_cliente() as cliente:
        vagas = ler_lista(baixar(ENDERECO), hoje)
        for vaga in vagas:
            pagina = baixar(vaga["link_oficial"])
            vaga["area"] = ler_campo(pagina, "Área Científica") or "a confirmar"
            # O IHC também divulga vagas de outras instituições.
            instituicao = ler_campo(pagina, "Instituição")
            if instituicao and "NOVA" not in instituicao:
                vaga["instituicao"], vaga["unidade"] = instituicao, ""
    return vagas
