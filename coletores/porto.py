"""Coletor da Universidade do Porto (Apply U.Porto).

Para rodar, a partir da pasta do projeto:
    python -m coletores.porto
"""

import csv
import json
import sys
import time
from datetime import date
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

ENDERECO = "https://www.apply.up.pt"
FONTE = "Universidade do Porto (Apply)"
IDENTIFICACAO = (
    "observatorio-investigacao/0.1 "
    "(+https://github.com/camilacostaf/observatorio-investigacao)"
)
PAUSA_SEGUNDOS = 2
PAUSA_PARA_RELER = 120
MAXIMO_DE_PAGINAS = 50  # evita um ciclo sem fim se o site mudar

CAMPOS = [
    "id", "titulo", "instituicao", "unidade", "cidade", "vinculo", "area",
    "grau_exigido", "data_abertura", "prazo", "link_oficial", "fonte",
    "primeira_vez_visto", "ultima_vez_visto",
]

VINCULOS = {
    "scholarships": "bolsa",
    "researchers-dl57": "contrato",
    "teachers": "docência",
    "staff": "outro",  # pessoal técnico e administrativo
}


# 1. Buscar -----------------------------------------------------------------

def baixar_pagina(cliente, numero):
    resposta = cliente.get(
        f"{ENDERECO}/search",
        params={"filters": "public_status:==:open", "page": numero},
    )
    resposta.raise_for_status()  # erro do site interrompe, em vez de virar "zero vagas"
    return resposta.text


# 2. Ler --------------------------------------------------------------------

def montar(lista, posicao):
    """Reconstrói um valor do JSON do site.

    O site guarda tudo numa lista única, e cada valor aponta para a posição
    de outros: {"area": 24} quer dizer "a área está na posição 24".
    """
    if posicao < 0:  # o site usa números negativos para "sem valor"
        return None
    valor = lista[posicao]
    if isinstance(valor, dict):
        return {chave: montar(lista, p) for chave, p in valor.items()}
    if isinstance(valor, list):
        if valor and isinstance(valor[0], str):  # ex.: ["ShallowReactive", 3]
            return montar(lista, valor[1])
        return [montar(lista, p) for p in valor]
    return valor


def ler_pagina(html):
    """Devolve (procedimentos, rótulos, paginação) de uma página de busca."""
    bloco = BeautifulSoup(html, "html.parser").find("script", id="__NUXT_DATA__")
    if bloco is None:
        raise ValueError("Porto: o bloco de dados sumiu. O site deve ter mudado.")
    lista = json.loads(bloco.string)
    posicao_dos_dados = lista[1]["data"]
    for conteudo in montar(lista, posicao_dos_dados).values():
        if isinstance(conteudo, dict) and "items" in conteudo:
            resultado = conteudo["items"]
            return resultado["items"], conteudo["labels"], resultado["pagination"]
    raise ValueError("Porto: a lista de vagas não está onde se esperava.")


# 3. Converter para o formato comum -----------------------------------------

def em_portugues(textos):
    return " ".join(((textos or {}).get("pt") or "").split())


def converter(procedimento, rotulos, hoje):
    # Só copiamos os campos de que precisamos. O site tem espaço para nomes
    # de júri, e eles não podem entrar nos nossos dados.
    codigo = f"{procedimento['prefix'] or ''}{procedimento['code'] or ''}"
    categoria = rotulos["professional_categories"].get(
        procedimento["professional_category_key"], {})
    unidade = rotulos["organizations"].get(procedimento["organization_key"], {})
    area = em_portugues(procedimento["area"])
    descricao = ": ".join(
        parte for parte in (em_portugues(categoria.get("title")), area) if parte)

    return {
        "id": f"porto-{procedimento['key']}",
        "titulo": f"{codigo} - {descricao}",
        "instituicao": "Universidade do Porto",
        "unidade": em_portugues(unidade.get("name")),
        "cidade": "Porto",
        "vinculo": VINCULOS.get(procedimento["type_key"], "a confirmar"),
        "area": area or "a confirmar",
        "grau_exigido": "desconhecido",  # a listagem não informa
        "data_abertura": procedimento["applications_start"] or "",
        "prazo": procedimento["applications_end"] or "",
        "link_oficial": f"{ENDERECO}/procedure/{procedimento['key']}",
        "fonte": FONTE,
        "primeira_vez_visto": hoje,
        "ultima_vez_visto": hoje,
    }


# 4. Juntar tudo ------------------------------------------------------------

def percorrer_paginas(cliente, hoje, pausa):
    """Lê todas as páginas. Devolve as vagas e o total anunciado pelo site."""
    vagas = {}  # a chave é o id: vaga vista duas vezes conta uma só
    for numero in range(1, MAXIMO_DE_PAGINAS + 1):
        procedimentos, rotulos, paginacao = ler_pagina(baixar_pagina(cliente, numero))
        for procedimento in procedimentos:
            vaga = converter(procedimento, rotulos, hoje)
            vagas[vaga["id"]] = vaga
        time.sleep(pausa)
        if numero >= paginacao["total_pages"]:
            break
    return list(vagas.values()), paginacao["total_items"]


def coletar(cliente=None, hoje=None, pausa=PAUSA_SEGUNDOS,
            pausa_para_reler=PAUSA_PARA_RELER):
    hoje = hoje or date.today().isoformat()
    cliente = cliente or httpx.Client(
        headers={"User-Agent": IDENTIFICACAO}, timeout=30, follow_redirects=True)
    with cliente:
        vagas, total = percorrer_paginas(cliente, hoje, pausa)
        if len(vagas) != total:
            # O site guarda cópias temporárias de cada página, com idades
            # diferentes. Logo após uma publicação elas não combinam: uma vaga
            # se repete e outra falta. Esperamos para as cópias se renovarem.
            print(f"Porto: lemos {len(vagas)} vagas de {total}. "
                  f"Nova leitura em {pausa_para_reler} segundos.", file=sys.stderr)
            time.sleep(pausa_para_reler)
            vagas, total = percorrer_paginas(cliente, hoje, pausa)
    if not vagas:
        raise RuntimeError("AVISO: o Porto devolveu zero vagas. Verificar o site.")
    if len(vagas) != total:
        print(f"AVISO: o Porto anuncia {total} vagas, mas lemos {len(vagas)}.", file=sys.stderr)
    return vagas


def gravar_csv(vagas, caminho):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig faz o Excel mostrar os acentos corretamente
    with caminho.open("w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=CAMPOS)
        escritor.writeheader()
        escritor.writerows(vagas)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    vagas = coletar()
    caminho = Path("dados") / f"porto-{date.today().isoformat()}.csv"
    gravar_csv(vagas, caminho)
    print(f"{len(vagas)} vagas gravadas em {caminho}")
