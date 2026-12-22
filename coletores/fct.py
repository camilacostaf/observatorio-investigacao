"""Coletor da FCT: concursos abertos de bolsas e de emprego científico.

Os outros tipos (projetos, infraestruturas, prémios) financiam instituições
e equipas. Não são vagas, por isso ficam de fora.
"""

import re
import time
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar

ENDERECO = "https://www.fct.pt"
FONTE = "FCT"
ACEITA_ZERO = True  # os concursos da FCT abrem só em algumas épocas do ano

# código do filtro no site: (nome que o site mostra, nosso vínculo)
TIPOS = {"6": ("Bolsas", "bolsa"), "4": ("Emprego científico", "contrato")}
MAXIMO_DE_PAGINAS = 10

MESES = ["jan", "fev", "mar", "abr", "mai", "jun",
         "jul", "ago", "set", "out", "nov", "dez"]


def ler_prazo(artigo):
    """O dia aparece como imagens de algarismos: number-3.svg e number-0.svg = 30."""
    dia = "".join(
        re.search(r"number-(\d)", imagem["src"]).group(1)
        for imagem in artigo.select(".day img"))
    mes_e_ano = artigo.select_one(".month")
    if not dia or mes_e_ano is None:
        return ""
    mes, ano = limpar(mes_e_ano.text).lower().split()
    return date(int(ano), MESES.index(mes[:3]) + 1, int(dia)).isoformat()


def ler_concursos(html, vinculo, hoje):
    vagas = []
    for artigo in BeautifulSoup(html, "html.parser").select("article.calendar"):
        caminho = artigo.a["href"]
        vagas.append({
            "id": "fct-" + caminho.strip("/").split("/")[-1],
            "titulo": limpar(artigo.select_one(".calendar__title").text),
            "instituicao": "Fundação para a Ciência e a Tecnologia",
            "unidade": "",
            "cidade": "",  # o local depende da instituição que acolhe o bolseiro
            "vinculo": vinculo,
            "area": "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": "",
            "prazo": ler_prazo(artigo),
            "link_oficial": ENDERECO + caminho if caminho.startswith("/") else caminho,
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def conferir_site(html):
    """Como zero vagas é possível aqui, conferimos se a página ainda é a que conhecemos."""
    pagina = BeautifulSoup(html, "html.parser")
    for codigo, (nome, _) in TIPOS.items():
        caixa = pagina.select_one(f'input[name="type"][value="{codigo}"]')
        rotulo = caixa and pagina.select_one(f'label[for="{caixa["id"]}"]')
        if not rotulo or limpar(rotulo.text) != nome:
            raise ValueError(f"FCT: o filtro '{nome}' mudou. Verificar o site.")
    if not pagina.select("article.calendar"):
        raise ValueError("FCT: nenhum concurso aberto de nenhum tipo. Verificar o site.")


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    vagas = {}

    def baixar(**filtros):
        resposta = cliente.get(f"{ENDERECO}/concursos/", params={"tab": "open", **filtros})
        resposta.raise_for_status()
        time.sleep(pausa)
        return resposta.text

    with cliente or criar_cliente() as cliente:
        conferir_site(baixar())
        for codigo, (_, vinculo) in TIPOS.items():
            for numero in range(1, MAXIMO_DE_PAGINAS + 1):
                pagina = ler_concursos(baixar(type=codigo, paged=numero), vinculo, hoje)
                novas = {v["id"]: v for v in pagina if v["id"] not in vagas}
                if not novas:
                    break
                vagas.update(novas)
    return list(vagas.values())
