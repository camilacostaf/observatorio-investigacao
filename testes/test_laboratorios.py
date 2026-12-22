"""Testes do LIP, IPMA, INIAV e INSA (22/12/2026)."""

from pathlib import Path

import pytest

from coletores import comum, iniav, insa, ipma, lip
from limpeza import achar_repetidas, descobrir_areas

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"
BOLSAS, CONCURSOS = iniav.LISTAS


def ler(nome):
    return (PAGINAS / nome).read_text(encoding="utf-8")


def test_ipma_bolsas():
    [vaga] = ipma.ler_lista(ler("ipma_bolsas.html"), "bolsas", HOJE)
    comum.validar(vaga)
    assert (vaga["id"], vaga["prazo"]) == ("ipma-2026-030-bi", "2027-01-08")
    assert descobrir_areas(vaga["area"], vaga["titulo"]) == ["Ciências exatas e naturais"]


def test_ipma_investigador_liga_ao_diario():
    [vaga] = ipma.ler_lista(ler("ipma_investigacao.html"), "investigacao", "2026-11-10")
    comum.validar(vaga)
    assert vaga["titulo"] == "Investigador Doutorado (Ref. Aviso 25041/2026/2)"
    assert vaga["vinculo"] == "contrato"
    diario = vaga | {"id": "dr-aviso-25041-2026-2-1197639529", "titulo": "x", "fonte": "DR"}
    assert achar_repetidas([diario, vaga]) == {diario["id"]: vaga["id"]}


def test_ipma_anuncio_que_nao_se_consegue_ler_interrompe():
    pagina = ler("ipma_bolsas.html").replace("08-01-2027", "a definir")
    with pytest.raises(ValueError, match="Verificar o site"):
        ipma.ler_lista(pagina, "bolsas", HOJE)


def test_iniav_bolsas():
    assert iniav.ler_lista(ler("iniav_bolsas.html"), BOLSAS, HOJE) == []
    [vaga] = iniav.ler_lista(ler("iniav_bolsas.html"), BOLSAS, "2026-12-10")[:1]
    comum.validar(vaga)
    assert (vaga["id"], vaga["data_abertura"], vaga["prazo"]) == (
        "iniav-44-2026-bi", "2026-12-03", "2026-12-18")
    assert vaga["titulo"].startswith("Bolsa de Investigação para Licenciado (BI), projeto PEPAC")


def test_iniav_investigador_sem_os_tecnicos():
    # Em 22/12 e em outubro havia também concursos de técnicos e assistentes.
    [vaga] = iniav.ler_lista(ler("iniav_concursos.html"), CONCURSOS, "2026-10-20")
    comum.validar(vaga)
    assert vaga["id"] == "iniav-25480-2026-2"
    assert descobrir_areas(vaga["area"], vaga["titulo"]) == ["Ciências agrárias e veterinárias"]


def test_insa():
    vagas = insa.ler_lista(ler("insa.html"), HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    assert len(vagas) == len({v["id"] for v in vagas}) == 3
    assert {(v["data_abertura"], v["prazo"]) for v in vagas} == {("2026-12-16", "2026-12-30")}
    assert vagas[1]["area"] == (
        "Estatística, Bioestatística, Ciência dos Dados, Matemática ou áreas afins")


def test_insa_sem_mobilidade():
    assert insa.ler_lista(ler("insa.html"), "2026-08-05") == []


def test_insa_investigador_liga_ao_diario():
    pagina = ("<li><a href='https://x.pt/uploads/aviso.pdf'>Aviso n.º 19897/2026/2</a>, de 12 de "
              "agosto – Procedimento concursal para um investigador auxiliar "
              "<strong>Prazo de candidatura: 16/12/2026 a 30/12/2026</strong></li>")
    [vaga] = insa.ler_lista(pagina, HOJE)
    comum.validar(vaga)
    assert vaga["vinculo"] == "contrato"
    diario = vaga | {"id": "dr-aviso-19897-2026-2-1197639529", "titulo": "x", "fonte": "DR"}
    assert achar_repetidas([diario, vaga]) == {diario["id"]: vaga["id"]}


def test_lip():
    vagas = lip.ler_lista(ler("lip.html"), HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    assert [(v["id"], v["vinculo"]) for v in vagas] == [
        ("lip-1087", "contrato"), ("lip-1086", "bolsa")]
    assert vagas[0]["titulo"] == "Investigador(a) Científico-Técnico Especialista"
    assert descobrir_areas(vagas[0]["area"], "") == ["Ciências exatas e naturais"]


def test_lip_nao_assume_que_tudo_e_fisica():
    [vaga] = lip.ler_lista(ler("lip.html"), "2026-11-20")[-1:]
    assert vaga["area"] == "Engenharia Informática, Ciência de Dados e Inteligência Artificial"


def test_lip_so_investigacao():
    # Em agosto só estava aberto um lugar de programador.
    assert lip.ler_lista(ler("lip.html"), "2026-08-15") == []


@pytest.mark.parametrize("ler_lista", [
    lambda html: ipma.ler_lista(html, "bolsas", HOJE),
    lambda html: iniav.ler_lista(html, BOLSAS, HOJE),
    lambda html: insa.ler_lista(html, HOJE), lambda html: lip.ler_lista(html, HOJE)])
def test_pagina_diferente_interrompe(ler_lista):
    with pytest.raises(ValueError, match="Verificar o site"):
        ler_lista("<p>Novo portal</p>")
