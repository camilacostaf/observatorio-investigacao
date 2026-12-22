"""Testes da UTAD e da Beira Interior com páginas de 22/12/2026."""

from pathlib import Path

import pytest

from coletores import comum, ubi, utad
from limpeza import achar_repetidas, descobrir_areas

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"
UTAD = (PAGINAS / "utad.html").read_text(encoding="utf-8")
UBI = (PAGINAS / "ubi.html").read_text(encoding="utf-8")


def test_utad_le_as_bolsas():
    vagas = utad.ler_bolsas(UTAD, HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    assert len(vagas) == 3
    primeira = vagas[0]
    assert primeira["id"] == "utad-5516"
    assert primeira["titulo"].startswith("Bolsas de investigação: BeePro - Controlo")
    assert primeira["titulo"].endswith("(Ref. BI/UTAD/73/2026)")
    assert primeira["area"] == "Ciência Animal e Ciências Veterinárias"
    assert (primeira["data_abertura"], primeira["prazo"]) == ("2026-11-26", "2026-12-25")


def test_utad_so_dentro_do_periodo():
    assert len(utad.ler_bolsas(UTAD, "2026-12-01")) == 1
    assert len(utad.ler_bolsas(UTAD, "2026-12-26")) == 2
    assert utad.ler_bolsas(UTAD, "2027-01-01") == []


def test_utad_sem_bolsas_e_zero_mas_pagina_trocada_e_erro():
    so_o_filtro = UTAD[:UTAD.index("</select>") + 9]
    assert utad.ler_bolsas(so_o_filtro, HOJE) == []
    with pytest.raises(ValueError, match="Verificar o site"):
        utad.ler_bolsas("<html></html>", HOJE)
    with pytest.raises(ValueError, match="formato desconhecido"):
        utad.ler_bolsas(UTAD.replace("Período de candidatura", "Prazo"), HOJE)


def test_ubi_le_so_os_abertos():
    vagas = ubi.ler_concursos(UBI, HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    assert len(vagas) == 7
    assert {v["vinculo"] for v in vagas} == {"docência"}
    assert vagas[0]["id"] == "ubi-edital-1453-2026"
    assert vagas[0]["titulo"] == (
        "Professor auxiliar: Arquitetura (Arquitetura/Projeto) (Ref. Edital n.º 1453/2026)")
    assert vagas[0]["prazo"] == "2026-12-30"
    assert vagas[1]["area"] == "Ciências Aeroespaciais"
    assert descobrir_areas(vagas[1]["area"], vagas[1]["titulo"]) == ["Engenharia e tecnologia"]
    assert " " not in vagas[0]["link_oficial"]


def test_ubi_investigador_e_contrato():
    # Hoje a tabela de investigadores está em branco; preenchemos com uma linha da de docentes.
    corte = UBI.index("Investigador")
    linha = UBI[UBI.index("<tr>", UBI.index("Registration")):UBI.index("1454/2026")]
    linha = linha[:linha.index("</tr>") + 5]
    com_vaga = UBI[:corte] + UBI[corte:].replace("</tbody>", linha + "</tbody>", 1)
    [vaga] = [v for v in ubi.ler_concursos(com_vaga, HOJE) if v["vinculo"] == "contrato"]
    assert vaga["titulo"].startswith("Investigador auxiliar: Arquitetura")


def test_ubi_erro_antigo_nao_para_a_coleta_mas_erro_em_aberto_para():
    # Um concurso de 2023 está escrito "Edital nº 1518 2023", sem a barra.
    assert len(ubi.ler_concursos(UBI.replace("1182/2026", "1182 2026"), HOJE)) == 7
    with pytest.raises(ValueError, match="formato desconhecido"):
        ubi.ler_concursos(UBI.replace("1453/2026", "1453 2026"), HOJE)
    with pytest.raises(ValueError, match="Verificar o site"):
        ubi.ler_concursos("<html></html>", HOJE)


def test_ubi_e_ligada_ao_diario():
    vaga = ubi.ler_concursos(UBI, HOJE)[0]
    diario = vaga | {"id": "dr-edital-1453-2026-1207000001", "titulo": "Concurso", "fonte": "DR"}
    assert achar_repetidas([vaga, diario]) == {diario["id"]: vaga["id"]}
