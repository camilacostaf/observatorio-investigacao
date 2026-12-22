"""Coletor dos concursos de investigadores da Universidade de Évora.

Desde 2026 saem num portal próprio, que usa o mesmo sistema da Guarda. O portal também
traz chefias e técnicos, que não entram no observatório.
"""

import sys
from datetime import date

from coletores import politecnica_guarda
from coletores.comum import PAUSA_SEGUNDOS, criar_cliente
from coletores.leiria import baixar_paginas

ENDERECO = "https://recrutamento.uevora.pt/processos-ativos"
FONTE = "Universidade de Évora (investigadores)"
ACEITA_ZERO = True  # sem concursos, a página diz isso por escrito


def ler_lista(html, hoje):
    vagas = politecnica_guarda.ler_lista(
        html, hoje, "Universidade de Évora", FONTE, ENDERECO, "uevora-rh")
    for vaga in vagas:
        if vaga["vinculo"] == "docência":
            # Os docentes vêm de uevora_docentes.py. Se mudarem para cá, queremos saber.
            print(f"AVISO: {FONTE}: há um docente neste portal: {vaga['titulo'][:100]}",
                  file=sys.stderr)
    return [vaga | {"cidade": "Évora"} for vaga in vagas if vaga["vinculo"] == "contrato"]


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        return [vaga for html in baixar_paginas(cliente, ENDERECO, pausa)
                for vaga in ler_lista(html, hoje)]
