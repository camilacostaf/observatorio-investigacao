"""Testes das bolsas da NOVA FCSH, com a página de 22/12/2026."""

from pathlib import Path

import pytest

from coletores import comum, nova_fcsh
from limpeza import descobrir_areas

PAGINA = (Path(__file__).parent / "paginas" / "fcsh.html").read_text(encoding="utf-8")
HOJE = "2026-12-22"


def test_so_as_abertas_e_sem_a_versao_inglesa():
    vagas = nova_fcsh.ler_lista(PAGINA, HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    assert [(v["titulo"], v["area"], v["prazo"]) for v in vagas] == [
        ("Bolsa de Investigação (BI) para licenciado, IPRI", "Ciência Política", "2027-01-04"),
        ("Bolsa de Investigação (BI) para doutorando, IEM", "Arqueologia", "2026-12-23")]
    # Dia 18 havia mais duas, e a do CRIA tem também um link em inglês.
    assert len(nova_fcsh.ler_lista(PAGINA, "2026-12-18")) == 4


def test_areas():
    vagas = nova_fcsh.ler_lista(PAGINA, "2026-12-18")
    assert [descobrir_areas(v["area"], v["titulo"]) for v in vagas] == [
        ["Ciências sociais"], ["Humanidades e artes"], ["Humanidades e artes"],
        ["Ciências sociais"]]


def test_ihc_vem_da_sua_propria_fonte():
    vagas = nova_fcsh.ler_lista(PAGINA.replace("IPRI", "IHC"), HOJE)
    assert [v["unidade"] for v in vagas] == ["Faculdade de Ciências Sociais e Humanas, IEM"]


def test_bolsa_sem_prazo_avisa(capsys):
    pagina = PAGINA.replace("Data limite: 4 de janeiro de 2027", "Prazo no edital")
    assert len(nova_fcsh.ler_lista(pagina, HOJE)) == 1
    assert "sem prazo legível" in capsys.readouterr().err


def test_zero_so_quando_a_pagina_e_a_certa():
    vazia = "<p>Nesta página, encontra todos os concursos para bolseiros atualmente abertos</p>"
    assert nova_fcsh.ler_lista(vazia, HOJE) == []
    with pytest.raises(ValueError):
        nova_fcsh.ler_lista("<p>Em manutenção</p>", HOJE)
