"""Testes de Santarém, Castelo Branco, Guarda e Cávado e Ave (22/12/2026)."""

from pathlib import Path

import pytest

from coletores import comum
from coletores import politecnica_castelo_branco as upcb
from coletores import politecnica_cavado_ave as upca
from coletores import politecnica_guarda as upg
from coletores import politecnica_santarem as upsantarem
from limpeza import achar_repetidas, descobrir_areas

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"
DOCENTES, INVESTIGADORES, BOLSAS = upca.LISTAS


def ler(nome):
    return (PAGINAS / nome).read_text(encoding="utf-8")


def test_guarda_so_vagas_abertas_e_sem_tecnicos():
    [vaga] = upg.ler_lista(ler("upg.html"), "2025-06-20")
    comum.validar(vaga)
    assert (vaga["id"], vaga["vinculo"], vaga["prazo"]) == ("upg-105", "bolsa", "2025-06-27")
    assert vaga["titulo"].endswith("(Ref. PC00011-2025)")
    # Neste dia só estava aberto um concurso de assistente operacional.
    assert upg.ler_lista(ler("upg.html"), "2025-01-05") == []


def test_guarda_zero_so_quando_a_pagina_diz():
    assert upg.ler_lista(ler("upg_vazia.html"), HOJE) == []
    with pytest.raises(ValueError, match="Verificar o site"):
        upg.ler_lista("<p>Site em manutenção</p>", HOJE)


def test_castelo_branco():
    [vaga] = upcb.ler_lista(ler("upcb.html"), HOJE)
    comum.validar(vaga)
    assert vaga["id"] == "upcb-bolsa-de-investigacao-2-2026-12-22"
    assert vaga["prazo"] == "2027-01-11"
    assert "projeto RECAPTAR" in vaga["titulo"]


def test_castelo_branco_docentes_sem_os_nao_docentes():
    vagas = upcb.ler_lista(ler("upcb.html"), "2026-07-28")
    assert {v["vinculo"] for v in vagas} == {"docência"}
    veterinaria = next(v for v in vagas if v["id"] == "upcb-professor-adjunto-9-2026-07-16")
    assert veterinaria["prazo"] == "2026-08-27"
    assert descobrir_areas(veterinaria["area"], veterinaria["titulo"]) == [
        "Ciências agrárias e veterinárias"]


def test_castelo_branco_categoria_nova_interrompe():
    pagina = ler("upcb.html").replace("/concursos/docente/", "/concursos/leitores/")
    with pytest.raises(ValueError, match="Verificar o site"):
        upcb.ler_lista(pagina, HOJE)


def test_santarem():
    [vaga] = upsantarem.ler_lista(ler("upsantarem.html"), HOJE)
    comum.validar(vaga)
    assert vaga["id"] == "upsantarem-bi-agrov-doencas-02-2026"
    assert (vaga["data_abertura"], vaga["prazo"]) == ("2026-12-22", "2027-01-08")
    assert len(upsantarem.ler_lista(ler("upsantarem.html"), "2026-11-10")) == 3


@pytest.mark.parametrize("texto, periodo", [
    ("22 de dezembro de 2026 a 08 de janeiro de 2027", ("2026-12-22", "2027-01-08")),
    ("de 02 a 13 de novembro de 2026", ("2026-11-02", "2026-11-13")),
    ("de 28 de outubro a 10 de novembro de 2026", ("2026-10-28", "2026-11-10")),
])
def test_santarem_mes_e_ano_escritos_uma_vez_so(texto, periodo):
    assert upsantarem.ler_periodo("Prazo de candidatura: " + texto) == periodo


def test_cavado_ave_docentes():
    vagas = upca.ler_lista(ler("upca_docentes.html"), DOCENTES, HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    assert [(v["id"], v["prazo"]) for v in vagas] == [
        ("upca-edital-1523-2026", "2027-01-14"), ("upca-edital-1440-2026", "2027-01-04")]
    assert vagas[0]["titulo"] == ("Professor Adjunto, área disciplinar de Saúde, Ambiente e "
                                  "Tecnologias Industriais (Ref. Edital n.º 1523/2026)")
    assert descobrir_areas(vagas[0]["area"], vagas[0]["titulo"]) == [
        "Ciências médicas e da saúde", "Engenharia e tecnologia"]
    assert vagas[0]["unidade"] == "Escola Superior de Tecnologia"


def test_cavado_ave_investigador():
    [vaga] = upca.ler_lista(ler("upca_investigadores.html"), INVESTIGADORES, "2026-06-05")
    comum.validar(vaga)
    assert vaga["vinculo"] == "contrato"
    assert descobrir_areas(vaga["area"], vaga["titulo"]) == ["Engenharia e tecnologia"]


def test_cavado_ave_bolsa_so_entra_quando_abre():
    assert upca.ler_lista(ler("upca_bolsas.html"), BOLSAS, HOJE) == []
    vagas = upca.ler_lista(ler("upca_bolsas.html"), BOLSAS, "2026-12-23")
    assert [v["id"][-1] for v in vagas] == ["b", "a"]
    assert {(v["data_abertura"], v["prazo"]) for v in vagas} == {("2026-12-23", "2027-01-07")}


def test_cavado_ave_prazo_prorrogado_vale_o_ultimo():
    pagina = ("<h3 class='accordion-title'>Edital n.º 15/2026</h3><p>Publicado em 06/01/2026</p>"
              "<p>Candidaturas até 17/02/2026</p><p>prazo de candidaturas até 24/02/2026</p>")
    [vaga] = upca.ler_lista(pagina, DOCENTES, "2026-02-20")
    assert vaga["prazo"] == "2026-02-24"


def test_cavado_ave_pagina_diferente_interrompe():
    with pytest.raises(ValueError, match="Verificar o site"):
        upca.ler_lista("<p>Novo portal</p>", BOLSAS, HOJE)


def test_cavado_ave_junta_com_o_diario():
    vaga = upca.ler_lista(ler("upca_docentes.html"), DOCENTES, HOJE)[0]
    diario = vaga | {"id": "dr-edital-extrato-1523-2026-1197639529", "titulo": "x", "fonte": "DR"}
    assert achar_repetidas([diario, vaga]) == {diario["id"]: vaga["id"]}
