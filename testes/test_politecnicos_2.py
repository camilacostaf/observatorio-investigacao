"""Testes das politécnicas de Bragança, Viana do Castelo e Setúbal (22/12/2026)."""

import json
from pathlib import Path

import pytest

from coletores import comum
from coletores import politecnica_braganca as upb
from coletores import politecnica_setubal as ups
from coletores import politecnica_viana as upvc
from limpeza import achar_repetidas, descobrir_areas

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"


def ler(nome):
    return (PAGINAS / nome).read_text(encoding="utf-8")


def braganca():
    return json.loads(ler("upb_abertos.json"))


def test_braganca_sem_tecnicos():
    vagas = upb.ler_lista(braganca(), HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    assert len(vagas) == 14  # eram 17, com 3 técnicos superiores
    assert {v["vinculo"] for v in vagas} == {"bolsa", "docência"}
    mirandela = next(v for v in vagas if v["id"] == "upb-1149")
    assert (mirandela["cidade"], mirandela["prazo"]) == ("Mirandela", "2027-01-15")


def test_braganca_o_projeto_distingue_as_bolsas():
    titulos = [v["titulo"] for v in upb.ler_lista(braganca(), HOJE)]
    assert len(set(titulos)) == 14
    assert any(t.endswith("projeto PADEL OLYMPIC LAB (CP/893/2024) (Ref. R752289)")
               for t in titulos)


def test_braganca_carreira_nova_fica_a_confirmar():
    lista = braganca()
    lista["data"][0]["carreira"] = "Bolseio"
    assert upb.ler_lista(lista, HOJE)[0]["vinculo"] == "a confirmar"


def test_braganca_lista_cortada_ou_diferente_interrompe():
    for resposta in ({}, braganca() | {"total": 250}):
        with pytest.raises(ValueError, match="Verificar o site"):
            upb.ler_lista(resposta, HOJE)
    assert upb.ler_lista({"data": [], "total": 0}, HOJE) == []


def test_viana():
    vagas, sem_prazo = upvc.ler_pagina(ler("upvc.html"), HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    assert [v["id"] for v in vagas] == [
        "upvc-edital-1554-2026",
        "upvc-edital-prometheus-ilmenau-2-fct-unipvc-signed",
        "upvc-edital-prometheus-univpm-rsoe-22-fct-unipvc-signed",
        "upvc-edital-prometheus-ilmenau-fct-unipvc-signed",
        "upvc-bi-01-2026-sanitop", "upvc-bi-05-2026-dfence"]
    assert vagas[0]["titulo"] == (
        "Professor(a) adjunto(a), para o grupo disciplinar de Artes Design e Humanidades, "
        "área disciplinar de Audiovisuais e Produção dos Média, especialidade de Realização "
        "e Imagem em Cinema (Ref. Edital n.º 1554/2026)")
    assert vagas[5]["titulo"].startswith("Bolsa de Investigação em Ciências Agrárias")
    assert len(sem_prazo) == 2  # editais 1399 e 1375


def test_viana_investigador_e_contrato():
    vagas, _ = upvc.ler_pagina(ler("upvc.html"), "2026-10-20")
    investigador = next(v for v in vagas if v["id"] == "upvc-aviso-25346-2026-2")
    assert investigador["vinculo"] == "contrato"


def test_viana_e_braganca_ligam_ao_diario():
    vaga = upvc.ler_pagina(ler("upvc.html"), HOJE)[0][0]
    outra = upb.ler_lista(braganca(), HOJE)[0]
    vagas = [vaga, outra]
    for ato in ("edital-1554-2026", "aviso-29984-2026-2"):
        vagas.append(vaga | {"id": f"dr-{ato}-1197639529", "titulo": "x", "fonte": "DR"})
    assert achar_repetidas(vagas) == {vagas[2]["id"]: vaga["id"], vagas[3]["id"]: outra["id"]}


def test_setubal_so_com_vaga_tecnica():
    assert ups.ler_pagina(ler("ups.html"), HOJE) == []


def test_setubal_docente():
    # Ainda não vimos uma vaga docente real: trocamos a categoria da vaga técnica.
    html = ler("ups.html").replace("Pessoal técnico, especialista e de gestão", "Pessoal docente")
    [vaga] = ups.ler_pagina(html, HOJE)
    comum.validar(vaga)
    assert (vaga["vinculo"], vaga["data_abertura"], vaga["prazo"]) == (
        "docência", "2026-11-09", "2026-12-31")
    assert vaga["titulo"].endswith("(Ref. OE202611/0372)")


@pytest.mark.parametrize("antes, depois", [
    ("Pessoal técnico, especialista e de gestão", "Categoria nova"),
    ("CANDIDATURAS ABERTAS", "Outra página")])
def test_setubal_formato_desconhecido_interrompe(antes, depois):
    html = ler("ups.html").replace(antes, depois).replace("Candidaturas Abertas", depois)
    with pytest.raises(ValueError, match="Verificar o site"):
        ups.ler_pagina(html, HOJE)


def test_viana_pagina_trocada_interrompe():
    with pytest.raises(ValueError, match="Verificar o site"):
        upvc.ler_pagina("<html></html>", HOJE)


def test_tecnologias_de_diagnostico_sao_saude():
    vaga = upb.ler_lista(braganca(), HOJE)[0]
    assert vaga["area"].startswith("Tecnologias de Diagnóstico e Terapêutica, subáreas")
    assert descobrir_areas(vaga["area"], vaga["titulo"]) == ["Ciências médicas e da saúde"]
