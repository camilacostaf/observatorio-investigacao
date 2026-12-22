"""Coletor do portal de recrutamento da Universidade do Minho.

O portal tem docentes, investigadores e pessoal técnico. As bolsas não passam
por ele: cada centro publica as suas.
"""

import re
import time
from datetime import date, datetime

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar

ENDERECO = "https://recrutamento.uminho.pt/portal-recrutamento/frontoffice"
FONTE = "Universidade do Minho"
ACEITA_ZERO = True  # a página diz quantos processos há, e nós conferimos

# O tipo vem no meio da referência: CTI-PTAG-135-26-USSIC(1)
TECNICOS = {"DIR", "PTAG"}  # dirigentes e pessoal técnico não entram no observatório
TIPOS = {"DOC": "docência", "INV": "contrato", "INVT": "contrato", "PI": "contrato"}


def descobrir_vinculo(referencia, titulo):
    for parte in referencia.split("-"):
        if parte in TIPOS:
            return TIPOS[parte]
    if re.search(r"investiga", titulo, re.I):
        return "contrato"
    if re.search(r"\b(professor|docente)", titulo, re.I):
        return "docência"
    return "a confirmar"


def ler_data_do_cartao(cartao, rotulo):
    achada = re.search(rf"{rotulo}: (\d{{2}}/\d{{2}}/\d{{4}})", limpar(cartao.text))
    return datetime.strptime(achada.group(1), "%d/%m/%Y").date().isoformat() if achada else ""


def ler_processos(html, hoje):
    pagina = BeautifulSoup(html, "html.parser")
    contagem = pagina.select_one(".concursos-results-count")
    total = re.match(r"\d+", limpar(contagem.text)) if contagem else None
    cartoes = pagina.select(".concurso-react-card")
    if not total or int(total.group()) != len(cartoes):
        raise ValueError(
            f"Minho: a página anuncia {total and total.group()} processos e mostra "
            f"{len(cartoes)}. Verificar o site.")
    vagas = []
    for cartao in cartoes:
        referencia = limpar(cartao.select_one(".concurso-react-ref").text)
        if TECNICOS & set(referencia.split("-")):
            continue
        titulo = limpar(cartao.select_one(".concurso-react-title").text)
        prazo = ler_data_do_cartao(cartao, "Fecho")
        # O portal mantém os processos fechados até à decisão final.
        if prazo and prazo < hoje:
            continue
        unidade = cartao.select_one(".concurso-react-meta .meta-item span")
        botao = cartao.select_one("button[onclick]")
        numero = re.search(r"concurso\.xhtml\?id=(\d+)", botao["onclick"]).group(1)
        area = re.search(
            r"áreas? (?:disciplinar(?:es)?|científicas?) (?:de|da|do|em) (.+?)(?:, |$)",
            titulo, re.I)
        vagas.append({
            "id": f"minho-{numero}",
            "titulo": f"{titulo} (Ref. {referencia})",
            "instituicao": "Universidade do Minho",
            "unidade": limpar(unidade.text) if unidade else "",
            "cidade": "",  # Braga ou Guimarães: o cartão não diz
            "vinculo": descobrir_vinculo(referencia, titulo),
            "area": area.group(1) if area else "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": ler_data_do_cartao(cartao, "Abertura"),
            "prazo": prazo,
            "link_oficial": f"{ENDERECO}/concurso.xhtml?id={numero}",
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(f"{ENDERECO}/concursos.xhtml",
                               headers={"Accept-Language": "pt-PT"})
        resposta.raise_for_status()
        time.sleep(pausa)
    return ler_processos(resposta.text, hoje)
