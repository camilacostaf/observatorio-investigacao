"""Coletor da Faculdade de Ciências da Universidade de Lisboa.

O portal junta a faculdade e a FCiências.ID, a associação que gere os seus projetos.
Os docentes já vêm do portal central (ulisboa.py): aqui só bolsas e contratos de projeto.
"""

import json
import re
import time
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada

ENDERECO = "https://concursus.ciencias.ulisboa.pt/concursos"
FONTE = "ULisboa, Faculdade de Ciências (bolsas e contratos)"
ACEITA_ZERO = True  # o histórico continua na lista e serve de conferência

# O site guarda milhares de concursos, do mais novo para o mais antigo, e não oferece
# um filtro que o robô possa usar. Seis páginas cobrem cerca de três meses.
PAGINAS = 6
TIPOS = {
    "Bolsas de I&D": "bolsa",
    "Bolsas de Doutoramento": "bolsa",
    "Decreto-Lei n.º 57/2016 - Contratação de Doutorados": "contrato",
    "Projetos Contratação Investigadores": "contrato",
}
AREA = re.compile(r"Área Científica: *(.+?)(?:, ou áreas afins)? *(?:\.|<br|$)", re.I)


def ler_lista(html, hoje):
    bloco = BeautifulSoup(html, "html.parser").select_one("[data-page]")
    concursos = json.loads(bloco["data-page"])["props"].get("concursos") if bloco else None
    if not concursos or not concursos["data"]:
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for concurso in concursos["data"]:
        vinculo = TIPOS.get(concurso["tipo_concurso"])
        # O mesmo portal divulga documentos e reuniões, que não são vagas.
        if not vinculo or concurso["natureza_divulgacao"] != "Abertura de Concurso":
            continue
        abertura = (concurso["abertura"] or "")[:10]
        prazo = (concurso["encerramento"] or "")[:10]
        if not prazo or not abertura <= hoje <= prazo:
            continue
        titulo = limpar(concurso["descricao"])
        titulo = re.sub(r"^(?:atribuição de )?\d+ \(\w+\) ", "", titulo, flags=re.I)
        nome, separador, referencia = titulo.partition(" Ref.ª ")
        if nome.isupper():
            nome = nome.capitalize()
        if concurso["projeto_designacao"]:
            nome += f", projeto {limpar(concurso['projeto_designacao'])}"
        # Do texto do anúncio guardamos só a área.
        area = AREA.search(limpar(concurso["info_adicional"] or ""))
        vagas.append({
            "id": f"ciencias-{concurso['id']}",
            "titulo": f"{nome} (Ref. {referencia})" if separador else nome,
            "instituicao": "Universidade de Lisboa",
            "unidade": "Faculdade de Ciências",
            "cidade": "Lisboa",
            "vinculo": vinculo,
            "area": (area[1] if area else concurso["area_cientifica_nome"]) or "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": f"{ENDERECO}/{concurso['id']}",
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    vagas = {}  # um concurso publicado durante a visita empurra outro para a página seguinte
    with cliente or criar_cliente() as cliente:
        for numero in range(1, PAGINAS + 1):
            if numero > 1:
                time.sleep(pausa)
            resposta = cliente.get(ENDERECO, params={"page": numero})
            resposta.raise_for_status()
            vagas.update({vaga["id"]: vaga for vaga in ler_lista(resposta.text, hoje)})
    return list(vagas.values())
