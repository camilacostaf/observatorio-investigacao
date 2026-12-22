"""Coletores das fundações que pagam bolsas de investigação em Portugal.

Cada programa tem uma página fixa, que muda de datas a cada edição. Por isso a lista de
programas está aqui, escolhida à mão: um programa novo tem de ser acrescentado.
Ficam de fora as bolsas de estudo, de artes e para períodos no estrangeiro.
"""

import re
import time
from datetime import date
from types import SimpleNamespace

from bs4 import BeautifulSoup

from coletores.comum import (
    PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar, pagina_inesperada)

DIA = r"(\d{1,2} (?:de )?[a-zç]+ (?:de )?\d{4})"


def datas_la_caixa(texto):
    """Só o prazo: a página não diz quando o concurso abriu."""
    prazo = re.search(rf"Encerramento: {DIA}", texto)
    return ("", ler_data(prazo[1])) if prazo else None


def datas_gulbenkian(texto):
    datas = re.search(rf"Data de início {DIA}.*?Data de fim {DIA}", texto)
    return tuple(map(ler_data, datas.groups())) if datas else None


def datas_oriente(texto):
    """"1 a 31 Janeiro 2027": o mês e o ano valem para os dois dias."""
    datas = re.search(r"Datas de Candidatura (\d{1,2}) a (\d{1,2}) (?:de )?(\w+ (?:de )?\d{4})",
                      texto)
    return tuple(ler_data(f"{dia} {datas[3]}") for dia in datas.groups()[:2]) if datas else None


# endereço: (nome do programa, área como a fundação a descreve, grau exigido)
CTEM = "Ciências da saúde e da vida, tecnologia, engenharia, física, química, matemática"
LA_CAIXA = {
    "https://fundacaolacaixa.pt/pt/bolsas-doutoramento-inphinit-concurso-incoming":
        ("Bolsas de Doutoramento INPhINIT Incoming", CTEM, "desconhecido"),
    "https://fundacaolacaixa.pt/pt/bolsas-doutoramento-inphinit-concurso-retaining":
        ("Bolsas de Doutoramento INPhINIT Retaining", "Qualquer área", "desconhecido"),
    "https://fundacaolacaixa.pt/pt/bolsas-pos-doutoramento-junior-leader-concurso-incoming":
        ("Bolsas de Pós-Doutoramento Junior Leader Incoming", CTEM, "doutoramento"),
    "https://fundacaolacaixa.pt/pt/bolsas-pos-doutoramento-junior-leader-concurso-retaining":
        ("Bolsas de Pós-Doutoramento Junior Leader Retaining", CTEM, "doutoramento"),
}
GULBENKIAN = {
    "https://gulbenkian.pt/bolsas-lista/bolsas-gulbenkian-investigacao-em-cultura-portuguesa/":
        ("Bolsas de Investigação em Cultura Portuguesa para Estrangeiros", "Humanidades",
         "desconhecido"),
    "https://gulbenkian.pt/bolsas-lista/bolsas-gulbenkian-institute-for-advanced-study/":
        ("Bolsas do Gulbenkian Institute for Advanced Study", "a confirmar", "desconhecido"),
}
ORIENTE = {
    "https://www.foriente.pt/a-fundacao/bolsas/doutoramento":
        ("Bolsas de Doutoramento sobre Portugal e o Oriente", "Ciências sociais e humanas",
         "desconhecido"),
    "https://www.foriente.pt/a-fundacao/bolsas/investigacao":
        ("Bolsas de Investigação sobre Portugal e o Oriente", "Ciências sociais e humanas",
         "mestrado"),
}


def ler_programa(html, endereco, programa, fonte, ler_datas, hoje):
    """Devolve a vaga, ou None se as candidaturas não estiverem abertas hoje."""
    pagina = BeautifulSoup(html, "html.parser")
    for resto in pagina.select("script, style"):
        resto.decompose()
    datas = ler_datas(limpar(pagina.get_text(" ")))
    if not datas:
        raise pagina_inesperada(fonte, html)
    abertura, prazo = datas
    if not abertura <= hoje <= prazo:  # abertura vazia vem antes de qualquer data
        return None
    nome, area, grau = programa
    return {
        # O ano do prazo distingue as edições, que usam sempre o mesmo endereço.
        "id": re.sub(r"[^a-z0-9]+", "-", endereco.split("//")[1].split("/", 1)[0]
                     .removeprefix("www.").removesuffix(".pt")
                     + "-" + endereco.rstrip("/").rsplit("/", 1)[1]) + "-" + prazo[:4],
        "titulo": f"{nome}, edição com prazo em {prazo[:4]}",
        "instituicao": fonte,
        "unidade": "",
        "cidade": "",
        "vinculo": "bolsa",
        "area": area,
        "grau_exigido": grau,
        "data_abertura": abertura,
        "prazo": prazo,
        "link_oficial": endereco,
        "fonte": fonte,
        "primeira_vez_visto": hoje,
        "ultima_vez_visto": hoje,
    }


def criar_coletor(fonte, programas, ler_datas):
    """As três fundações diferem só na lista de programas e na forma de escrever as datas."""

    def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
        hoje = hoje or date.today().isoformat()
        vagas = []
        with cliente or criar_cliente() as cliente:
            for endereco, programa in programas.items():
                resposta = cliente.get(endereco)
                resposta.raise_for_status()
                vaga = ler_programa(resposta.text, endereco, programa, fonte, ler_datas, hoje)
                if vaga:
                    vagas.append(vaga)
                time.sleep(pausa)
        return vagas

    # Fora de época não há candidaturas abertas, por isso zero é normal.
    return SimpleNamespace(FONTE=fonte, ACEITA_ZERO=True, coletar=coletar)


la_caixa = criar_coletor("Fundação ”la Caixa”", LA_CAIXA, datas_la_caixa)
gulbenkian = criar_coletor("Fundação Calouste Gulbenkian", GULBENKIAN, datas_gulbenkian)
oriente = criar_coletor("Fundação Oriente", ORIENTE, datas_oriente)
