"""Testes do Minho com a página de 22/12/2026.

Só havia um processo, técnico e já fechado. O de investigador é o mesmo cartão
com a referência e o título de um aviso real do Diário da República.
"""

from pathlib import Path

import pytest

from coletores import comum, minho
from limpeza import achar_repetidas

PAGINA = (Path(__file__).parent / "paginas" / "minho.html").read_text(encoding="utf-8")
INVESTIGADOR = (PAGINA
    .replace("CTI-PTAG-135-26-USSIC(1)", "CTTI-PI-49-26-ISISE(1)")
    .replace("PROCESSO DE RECRUTAMENTO DE UM ESPECIALISTA DE SISTEMAS E TECNOLOGIAS DE INFORMAÇÃO",
             "Recrutamento de um investigador doutorado de nível inicial"))


def test_le_o_processo_ate_o_dia_do_fecho():
    [vaga] = minho.ler_processos(INVESTIGADOR, "2026-11-02")
    comum.validar(vaga)
    assert vaga["id"] == "minho-381"
    assert (vaga["data_abertura"], vaga["prazo"]) == ("2026-10-19", "2026-11-02")
    assert vaga["vinculo"] == "contrato"
    assert vaga["link_oficial"].endswith("/concurso.xhtml?id=381")
    assert minho.ler_processos(INVESTIGADOR, "2026-11-03") == []


def test_tecnico_nao_entra_no_observatorio():
    assert minho.ler_processos(PAGINA, "2026-10-20") == []


def test_contagem_diferente_dos_cartoes_interrompe():
    with pytest.raises(ValueError, match="anuncia 12 processos e mostra 1"):
        minho.ler_processos(PAGINA.replace("1 processos", "12 processos"), "2026-12-22")


def test_aviso_do_diario_e_ligado_ao_processo():
    [vaga] = minho.ler_processos(INVESTIGADOR, "2026-11-02")
    diario = vaga | {"id": "dr-aviso-extrato-31326-2026-1207007432", "titulo":
                     "Procedimento para um investigador ― CTTI-PI-49/26-ISISE(1)."}
    outro = diario | {"id": "dr-aviso-extrato-31327-2026-1207007433", "titulo":
                      "Procedimento para um investigador ― CTTI-PI-83-26-CEB(1)."}
    assert achar_repetidas([vaga, diario, outro]) == {diario["id"]: "minho-381"}
