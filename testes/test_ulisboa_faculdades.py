"""Testes das bolsas publicadas só nas faculdades de Lisboa (22/12/2026)."""

from pathlib import Path

import pytest

from coletores import comum
from coletores.ulisboa_faculdades import (
    EDUCACAO, IGOT, LETRAS, MEDICINA, PSICOLOGIA, ler_lista, ler_periodo_por_extenso)
from limpeza import descobrir_areas

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"
FACULDADES = {"letras": LETRAS, "educacao": EDUCACAO, "igot": IGOT,
              "medicina": MEDICINA, "psicologia": PSICOLOGIA}


def ler(nome, hoje):
    pagina = (PAGINAS / f"{nome}.html").read_text(encoding="utf-8")
    vagas = ler_lista(pagina, FACULDADES[nome], hoje)
    for vaga in vagas:
        comum.validar(vaga)
        assert vaga["vinculo"] == "bolsa"
    return vagas


def test_igot_sem_os_professores():
    vagas = ler("igot", HOJE)
    assert [(v["id"], v["data_abertura"], v["prazo"]) for v in vagas] == [
        ("igot-geomodlab-2026-2026-12-23", "2026-12-10", "2026-12-23"),
        ("igot-pr-mun-odivelas-bi-lic-2026-2026-12-23", "2026-12-10", "2026-12-23")]
    assert vagas[1]["titulo"] == (
        "Bolsa de Investigação para Licenciado/a (Ref. PR_MUN_ODIVELAS_BI_Lic_2026)")
    # Em julho só estavam abertos concursos de professores, que vêm do portal central.
    assert ler("igot", "2026-07-15") == []


def test_letras_area_vem_do_titulo_do_acordeao():
    [vaga] = ler("letras", "2026-10-20")
    assert vaga["titulo"] == (
        "Bolsa de Iniciação à Investigação para Estudante de Licenciatura ou Mestrado "
        "(Ref. CLUL_185_2026_BII_EstDeLicOuMest_UID_Outubro)")
    assert vaga["area"] == "Ciências da Linguagem"
    assert descobrir_areas(vaga["area"], "") == ["Humanidades e artes"]
    assert vaga["link_oficial"].endswith("_outubro_editalempt.pdf")
    # O período de audiência dos interessados (até 12/11) não é o prazo.
    assert vaga["prazo"] == "2026-10-23"
    # Em 30/10 já só estava aberta outra bolsa, de outra área.
    [outra] = ler("letras", "2026-10-30")
    assert outra["id"].startswith("letras-artis-186-2026")


def test_educacao_sem_tecnicos():
    # Em 22/12 só estava aberto um lugar de técnico superior.
    assert ler("educacao", HOJE) == []
    [vaga] = ler("educacao", "2026-09-17")
    assert vaga["titulo"] == 'Bolsa de Investigação, projeto "Redescola" (BI/07/2026)'
    assert vaga["data_abertura"] == ""
    assert descobrir_areas(vaga["area"], "") == ["Ciências sociais"]


def test_medicina():
    [vaga] = ler("medicina", "2026-05-15")
    assert (vaga["data_abertura"], vaga["prazo"]) == ("2026-05-11", "2026-05-22")
    assert vaga["area"] == "a confirmar"


def test_psicologia():
    [vaga] = ler("psicologia", "2026-04-08")
    assert vaga["titulo"] == (
        "Bolsa de Investigação (Mestre inscrito/a em doutoramento) (Ref. FPUL/FCT/BI/2026/02)")
    assert (vaga["data_abertura"], vaga["prazo"]) == ("2026-03-26", "2026-04-10")


def test_bolsa_deste_ano_sem_prazo_avisa(capsys):
    pagina = (PAGINAS / "psicologia.html").read_text(encoding="utf-8")
    pagina = pagina.replace("26 de março a 10 de abril de 2026", "a definir")
    assert ler_lista(pagina, PSICOLOGIA, "2026-04-08") == []
    assert "FPUL/FCT/BI/2026/02" in capsys.readouterr().err


@pytest.mark.parametrize("texto, periodo", [
    ("12 a 26 de agosto de 2024", ("2024-08-12", "2024-08-26")),
    ("de 2 a 13 de janeiro de 2023", ("2023-01-02", "2023-01-13")),
    ("26 de março a 10 de abril de 2026", ("2026-03-26", "2026-04-10")),
    ("20 de dezembro a 5 de janeiro de 2027", ("2026-12-20", "2027-01-05")),
    ("20 de dezembro de 2026 a 5 de janeiro de 2027", ("2026-12-20", "2027-01-05")),
    ("a definir", None)])
def test_periodo_por_extenso(texto, periodo):
    assert ler_periodo_por_extenso(texto) == periodo


@pytest.mark.parametrize("faculdade", FACULDADES.values())
def test_pagina_diferente_interrompe(faculdade):
    with pytest.raises(ValueError, match="Verificar o site"):
        ler_lista("<p>Novo portal</p>", faculdade, HOJE)
