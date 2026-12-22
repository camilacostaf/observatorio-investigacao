"""Coletor da Universidade dos Açores: docentes, investigadores e bolsas."""

import re
import sys
import time
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import (
    PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar, pagina_inesperada)

ENDERECO = "https://uac.pt/pt-pt/recrutamento"
FONTE = "Universidade dos Açores"
ACEITA_ZERO = True  # os concursos terminados continuam na página e servem de conferência

# O título de cada secção diz o vínculo. Dirigentes, técnicos e mobilidade ficam de fora.
SECOES = {"Professor": "docência", "Investigador": "contrato", "Bolsas de Investigação": "bolsa"}

PRAZO = re.compile(r"(?:Prazo|Data) limite[^:]*:\s*(.{0,60})", re.I)
DATA = re.compile(r"\d{1,2} de \w+ de \d{4}")
EDITAL = re.compile(r"/edital_?(\d+)-(\d{4})", re.I)
OFERTA_DO_BEP = re.compile(r"OE(\d{4})(\d{2})/\d+")  # OE202611/1050: novembro de 2026


def descobrir_prazo(titulo, texto, hoje):
    """Devolve o prazo, "" se estiver aberto com data errada, ou None se não estiver aberto."""
    indicado = PRAZO.search(texto)
    if not indicado or "terminado" in indicado.group(1).lower():
        return None  # sem prazo: só saiu o despacho, ainda não recebe candidaturas
    data = DATA.search(indicado.group(1))
    if not data:
        raise ValueError(f"UAc: prazo em formato desconhecido: {indicado.group(1)!r}")
    prazo = ler_data(data.group())
    if prazo >= hoje:
        return prazo
    oferta = OFERTA_DO_BEP.search(texto)
    if "abertas" in titulo and oferta and prazo[:7] < "-".join(oferta.groups()):
        # O prazo não pode ser anterior à publicação. Não adivinhamos o certo.
        print(f"AVISO: UAc: prazo impossível ({prazo}) em {titulo[:70]!r}", file=sys.stderr)
        return ""
    return None


def ler_concursos(html, hoje):
    vagas, lidos = [], 0
    for grupo in BeautifulSoup(html, "html.parser").select("div.jquery-ui-filter"):
        secao = grupo.find_previous(string=re.compile(r"^\s*(Concursos (Int|para)|Repos|Mobil)"))
        vinculo = next((v for nome, v in SECOES.items() if nome in (secao or "")), None)
        if not vinculo:
            continue
        for cabecalho in grupo.select("h3"):
            lidos += 1
            titulo = limpar(cabecalho.text)
            conteudo = cabecalho.find_next_sibling("div")
            prazo = descobrir_prazo(titulo, limpar(conteudo.text), hoje)
            if prazo is None:
                continue
            # Há também a versão em inglês e listas com nomes de candidatos: não as usamos.
            link = next((a["href"] for a in conteudo.select("a[href]")
                         if re.search(r"/(edital|aviso)", a["href"], re.I)), None)
            if not link:
                raise ValueError(f"UAc: não encontrei o edital de {titulo[:70]!r}")
            edital = EDITAL.search(link)
            campus = re.search(r"\(Campus (?:de )?([^)]+)\)", titulo)
            nome = titulo.split(" | ")[0].split(" - Candidaturas")[0].strip()
            if edital:
                nome += " (Ref. Edital n.º {}/{})".format(*edital.groups())
                codigo = "edital-{}-{}".format(*edital.groups())
            else:
                codigo = re.sub(r"\W+|_", "-", link.split("/")[-1].removesuffix(".pdf").lower())
            vagas.append({
                "id": f"uac-{codigo}",
                "titulo": nome,
                "instituicao": "Universidade dos Açores",
                "unidade": f"Campus de {campus.group(1)}" if campus else "",
                "cidade": campus.group(1) if campus else "",  # há três campus: não supomos
                "vinculo": vinculo,
                "area": "a confirmar",
                "grau_exigido": "desconhecido",
                "data_abertura": "",
                "prazo": prazo,
                "link_oficial": urljoin(ENDERECO, link),
                "fonte": FONTE,
                "primeira_vez_visto": hoje,
                "ultima_vez_visto": hoje,
            })
    if not lidos:
        raise pagina_inesperada(FONTE, html)
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(ENDERECO)
        resposta.raise_for_status()
        time.sleep(pausa)
    return ler_concursos(resposta.text, hoje)
