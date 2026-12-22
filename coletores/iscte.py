"""Coletor do Iscte: um só código para os dois portais de recrutamento.

A universidade tem um portal, e a associação Iscte Conhecimento e Inovação, que
contrata para os centros de investigação (CIES, DINÂMIA'CET, CEI, CIS), tem outro.
"""

import re
import time
from dataclasses import dataclass
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar

# A situação vem escrita em cada cartão. Só guardamos as abertas.
ABERTA = re.compile(r"Prazo de candidaturas até (\d{1,2} de \w+ de \d{4})")
ENCERRADA = re.compile(r"Candidaturas encerradas a ")

# Secção do portal: nosso vínculo. Uma secção nova interrompe a coleta, para
# alguém decidir o que ela é.
SECOES = {
    "Pessoal Docente": "docência",
    "Pessoal Técnico": "outro",
    "Pessoal Investigação": "contrato",
    "Pessoal Investigação Científica": "contrato",
    "Pessoal de Gestão IDT": "outro",
    # "Bolsa de interessados" é uma lista de candidatos para contratar, não uma bolsa.
    "Bolsas Interessados – Inv": "contrato",
    "Bolsas de Desenvolvimento de Competências": "bolsa",
    "Bolsas 3º ciclo": "bolsa",
    "Bolsas de I&D": "bolsa",
}
# Na secção de gestão também aparecem lugares de investigação.
INVESTIGACAO = re.compile(r"investigador|assistente de investigação|research(er| assistant)", re.I)

AREA_NO_TITULO = re.compile(
    r"\báreas? (?:disciplinar(?:es)?|científicas?) (?:de|da|do|em) (.+?)"
    r"(?:,? d[oa] (?:Departamento|Escola|Iscte)\b|$)", re.I)


@dataclass(frozen=True)
class Iscte:
    endereco: str
    FONTE: str
    prefixo: str
    # O portal mostra sempre as vagas encerradas, então a página nunca vem vazia,
    # mas pode não haver nenhuma aberta.
    ACEITA_ZERO = True

    def ler_lista(self, html, hoje):
        cartoes = 0
        vagas = []
        for secao in BeautifulSoup(html, "html.parser").select(".tab-jobs .tab-pane"):
            nome = limpar(secao.h3.text) if secao.h3 else ""
            for cartao in secao.select(".card-container"):
                cartoes += 1
                if nome not in SECOES:
                    raise ValueError(f"{self.FONTE}: secção desconhecida: {nome!r}")
                situacao = limpar(cartao.select_one(".primary-text").text)
                if ENCERRADA.match(situacao):
                    continue
                prazo = ABERTA.match(situacao)
                if not prazo:
                    raise ValueError(f"{self.FONTE}: situação desconhecida: {situacao[:60]!r}")
                vaga = self.ler_cartao(cartao, SECOES[nome], ler_data(prazo.group(1)), hoje)
                # O que ficou como "outro" é pessoal técnico, que não entra no observatório.
                if vaga["vinculo"] != "outro" and not vaga["titulo"].lower().startswith("cancelado"):
                    vagas.append(vaga)
        if not cartoes:
            raise ValueError(f"{self.FONTE}: nenhum anúncio na página. Verificar o site.")
        return vagas

    def ler_cartao(self, cartao, vinculo, prazo, hoje):
        link = cartao.select_one(".title a")
        titulo = limpar(link.text)
        if vinculo == "outro" and INVESTIGACAO.search(titulo):
            vinculo = "contrato"
        # Centro, número de lugares e referência, separados por ícones. O centro pode faltar.
        detalhes = [limpar(t) for t in cartao.select_one(".subhead").stripped_strings]
        referencia = next((d.removeprefix("Refº ") for d in detalhes if d.startswith("Refº ")), "")
        unidade = "" if re.match(r"\d+ |Refº", detalhes[0]) else detalhes[0]
        area = AREA_NO_TITULO.search(titulo)
        return {
            "id": f"{self.prefixo}-{link['href'].rstrip('/').split('/')[-1]}",
            "titulo": f"{titulo} (Ref. {referencia})" if referencia else titulo,
            "instituicao": "Iscte - Instituto Universitário de Lisboa",
            "unidade": unidade,
            "cidade": "Lisboa",
            "vinculo": vinculo,
            "area": area.group(1) if area else "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": "",
            "prazo": prazo,
            "link_oficial": self.endereco + link["href"],
            "fonte": self.FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        }

    def coletar(self, hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
        hoje = hoje or date.today().isoformat()

        def baixar(endereco):
            # Sem o idioma, o portal pode responder em inglês.
            resposta = cliente.get(endereco, headers={"Accept-Language": "pt-PT"})
            resposta.raise_for_status()
            time.sleep(pausa)
            return resposta.text

        with cliente or criar_cliente() as cliente:
            vagas = self.ler_lista(baixar(f"{self.endereco}/jobs"), hoje)
            for vaga in vagas:
                if vaga["area"] == "a confirmar":
                    vaga["area"] = ler_area(baixar(vaga["link_oficial"])) or "a confirmar"
        return vagas


def ler_area(html):
    """Da página da vaga lemos só o campo "Área Disciplinar", que nem sempre existe."""
    for rotulo in BeautifulSoup(html, "html.parser").select("p.title"):
        if limpar(rotulo.text) == "Área Disciplinar":
            valor = rotulo.find_next_sibling("p")
            return limpar(valor.text) if valor else ""
    return ""


UNIVERSIDADE = Iscte(
    endereco="https://recrutamento.iscte-iul.pt",
    FONTE="Iscte",
    prefixo="iscte",
)
CENTROS = Iscte(
    endereco="https://recrutamento.conhecimentoinovacao.iscte-iul.pt",
    FONTE="Iscte Conhecimento e Inovação",
    prefixo="iscte-ci",
)
