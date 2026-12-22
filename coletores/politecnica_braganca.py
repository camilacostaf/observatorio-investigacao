"""Coletor da Universidade Politécnica de Bragança: docentes, investigadores e bolsas.

A página de concursos abertos chega vazia e pede a lista à parte, já em dados (JSON).
Fazemos o mesmo pedido que o navegador de qualquer visitante faz, sem login.
"""

import re
from datetime import date

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar

LISTA = "https://concursos.unipb.pt/api/concurso"
FICHA = "https://concursos.unipb.pt/ui/#/public/concursos/detalhe/"
FONTE = "Universidade Politécnica de Bragança"
ACEITA_ZERO = True  # a resposta diz quantos concursos há, mesmo quando são zero
MAXIMO = 100

VINCULOS = {"Docente": "docência", "Bolseiro": "bolsa", "Bolsa": "bolsa",
            "Investigação": "contrato"}
FORA = {"Técnico Superior", "Assistente Técnico", "Assistente Operacional", "Informática",
        "Dirigente", "Dirigentes"}


def ler_lista(resposta, hoje):
    concursos = resposta.get("data")
    if concursos is None or resposta.get("total") != len(concursos):
        raise ValueError(f"{FONTE}: a lista veio incompleta ou noutro formato. Verificar o site.")
    vagas = []
    for concurso in concursos:
        abertura, prazo = concurso["dataInicio"][:10], concurso["dataFim"][:10]
        carreira = limpar(concurso["carreira"])
        if carreira in FORA or not abertura <= hoje <= prazo:
            continue
        resumo = limpar(concurso["resumo"])
        titulo = limpar(concurso["nome"]).rstrip(".")
        projeto = re.search(r"Projeto “([^”]+)”", resumo)
        if projeto:  # nas bolsas, o nome é sempre igual e só o projeto as distingue
            titulo += f", projeto {projeto[1]}"
        escola = re.search(r"para a (Escola .+)$", resumo)
        # "área disciplinar de Gestão", mas também "área Tecnologias de Diagnóstico"
        area = re.search(r"\bárea (?:disciplinar )?(?:de )?(.+)$", titulo)
        vagas.append({
            "id": f"upb-{concurso['concursoId']}",
            "titulo": f"{titulo} (Ref. {limpar(concurso['referencia'])})",
            "instituicao": FONTE,
            "unidade": escola[1] if escola else "",
            "cidade": ("Mirandela" if "Mirandela" in resumo else "Bragança") if escola else "",
            # O site já teve carreiras com erros de digitação ("Bolseio").
            "vinculo": VINCULOS.get(carreira, "a confirmar"),
            "area": area[1] if area else "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": f"{FICHA}{concurso['concursoId']}",
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(LISTA, params={
            "todos": "false", "sort": "dataFim,desc", "size": MAXIMO, "page": 0})
        resposta.raise_for_status()
        return ler_lista(resposta.json(), hoje)
