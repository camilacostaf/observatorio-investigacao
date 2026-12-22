"""Coletor das universidades que usam o sistema Apply: Porto, Coimbra, Aberta e NOVA FCSH."""

import json
import sys
import time
from dataclasses import dataclass
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar

PAUSA_PARA_RELER = 120
MAXIMO_DE_PAGINAS = 50  # evita um ciclo sem fim se o site mudar

# Os códigos internos mudam de universidade para universidade, mas a primeira
# palavra do tipo é estável: "Bolsas", "Docentes Público", "Corpo Técnico"...
VINCULOS = {
    "bolsas": "bolsa",
    "investigadores": "contrato",
    "investigador": "contrato",  # "Investigador de nível inicial", em Coimbra
    "docentes": "docência",
    "pessoal": "outro",  # pessoal técnico e administrativo
    "corpo": "outro",
}


# 1. Buscar -----------------------------------------------------------------

def baixar_pagina(cliente, endereco, numero):
    resposta = cliente.get(
        f"{endereco}/search",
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
        raise ValueError("Apply: o bloco de dados sumiu. O site deve ter mudado.")
    lista = json.loads(bloco.string)
    posicao_dos_dados = lista[1]["data"]
    for conteudo in montar(lista, posicao_dos_dados).values():
        if isinstance(conteudo, dict) and "items" in conteudo:
            resultado = conteudo["items"]
            return resultado["items"], conteudo["labels"], resultado["pagination"]
    raise ValueError("Apply: a lista de vagas não está onde se esperava.")


# 3. Converter para o formato comum -----------------------------------------

def em_portugues(textos):
    return limpar((textos or {}).get("pt"))


def descobrir_vinculo(tipo):
    primeira_palavra = tipo.lower().split(" ")[0]
    return VINCULOS.get(primeira_palavra, "a confirmar")


# 4. Uma universidade -------------------------------------------------------

@dataclass
class Apply:
    sigla: str
    instituicao: str
    cidade: str
    endereco: str
    ACEITA_ZERO: bool = False  # numa universidade pequena, zero pode ser verdade
    nome: str = ""  # quando o site é de uma faculdade, e não da universidade toda

    @property
    def FONTE(self):
        return f"{self.nome or self.instituicao} (Apply)"

    def converter(self, procedimento, rotulos, hoje):
        # Só copiamos os campos de que precisamos. O site tem espaço para nomes
        # de júri, e eles não podem entrar nos nossos dados.
        def rotulo(grupo, campo, nome="title"):
            item = (rotulos.get(grupo) or {}).get(procedimento[campo]) or {}
            return em_portugues(item.get(nome))

        codigo = f"{procedimento['prefix'] or ''}{procedimento['code'] or ''}"
        tipo = rotulo("procedure_types", "type_key")
        categoria = rotulo("professional_categories", "professional_category_key")
        unidade = rotulo("organizations", "organization_key", "name")
        area = em_portugues(procedimento["area"])
        descricao = ": ".join(parte for parte in (categoria or tipo, area) if parte)

        return {
            "id": f"{self.sigla}-{procedimento['key']}",
            "titulo": f"{codigo} - {descricao}",
            "instituicao": self.instituicao,
            # Coimbra não informa a faculdade: repetir a universidade não ajuda.
            "unidade": "" if unidade == self.instituicao else unidade,
            "cidade": self.cidade,
            "vinculo": descobrir_vinculo(tipo),
            "area": area or "a confirmar",
            "grau_exigido": "desconhecido",  # a listagem não informa
            "data_abertura": procedimento["applications_start"] or "",
            "prazo": procedimento["applications_end"] or "",
            "link_oficial": f"{self.endereco}/procedure/{procedimento['key']}",
            "fonte": self.FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        }

    def percorrer_paginas(self, cliente, hoje, pausa):
        """Lê todas as páginas. Devolve as vagas e o total anunciado pelo site."""
        vagas = {}  # a chave é o id: vaga vista duas vezes conta uma só
        for numero in range(1, MAXIMO_DE_PAGINAS + 1):
            html = baixar_pagina(cliente, self.endereco, numero)
            procedimentos, rotulos, paginacao = ler_pagina(html)
            for procedimento in procedimentos:
                vaga = self.converter(procedimento, rotulos, hoje)
                vagas[vaga["id"]] = vaga
            time.sleep(pausa)
            if numero >= paginacao["total_pages"]:
                break
        return list(vagas.values()), paginacao["total_items"]

    def coletar(self, hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS,
                pausa_para_reler=PAUSA_PARA_RELER):
        hoje = hoje or date.today().isoformat()
        with cliente or criar_cliente() as cliente:
            vagas, total = self.percorrer_paginas(cliente, hoje, pausa)
            if len(vagas) != total:
                # O site guarda cópias temporárias de cada página, com idades
                # diferentes. Logo após uma publicação elas não combinam: uma vaga
                # se repete e outra falta. Esperamos para as cópias se renovarem.
                print(f"{self.sigla}: lemos {len(vagas)} vagas de {total}. "
                      f"Nova leitura em {pausa_para_reler} segundos.", file=sys.stderr)
                time.sleep(pausa_para_reler)
                vagas, total = self.percorrer_paginas(cliente, hoje, pausa)
        if not vagas and not (self.ACEITA_ZERO and total == 0):
            raise RuntimeError(f"{self.sigla} devolveu zero vagas. Verificar o site.")
        if len(vagas) != total:
            print(f"AVISO: {self.sigla} anuncia {total} vagas, mas lemos {len(vagas)}.",
                  file=sys.stderr)
        return vagas


PORTO = Apply("porto", "Universidade do Porto", "Porto", "https://www.apply.up.pt")
COIMBRA = Apply("coimbra", "Universidade de Coimbra", "Coimbra", "https://www.apply.uc.pt")
ABERTA = Apply("aberta", "Universidade Aberta", "Lisboa", "https://apply.uab.pt",
               ACEITA_ZERO=True)
NOVA_FCSH = Apply("fcsh-rh", "Universidade NOVA de Lisboa", "Lisboa", "https://apply.fcsh.unl.pt",
                  ACEITA_ZERO=True, nome="NOVA FCSH")
