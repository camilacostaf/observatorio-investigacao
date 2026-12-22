"""Coletor dos docentes e investigadores da Universidade Politécnica de Santarém.

O portal usa o mesmo sistema da Guarda. As bolsas de investigação vêm de outra página
(politecnica_santarem.py): aqui ficam de fora, para não contarem duas vezes.
"""

from datetime import date

from coletores import politecnica_guarda
from coletores.comum import PAUSA_SEGUNDOS, criar_cliente
from coletores.leiria import baixar_paginas

ENDERECO = "https://recrutamento.ipsantarem.pt/processos-ativos"
FONTE = "Universidade Politécnica de Santarém (docentes)"
ACEITA_ZERO = True  # sem concursos, a página diz isso por escrito


def ler_lista(html, hoje):
    vagas = politecnica_guarda.ler_lista(
        html, hoje, "Universidade Politécnica de Santarém", FONTE, ENDERECO, "upsantarem-rh")
    return [vaga for vaga in vagas if vaga["vinculo"] != "bolsa"]


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        return [vaga for html in baixar_paginas(cliente, ENDERECO, pausa)
                for vaga in ler_lista(html, hoje)]
