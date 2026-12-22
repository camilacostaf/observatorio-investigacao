"""Testes dos centros do Minho com partes das páginas de 22/12/2026."""

from pathlib import Path

import httpx
import pytest

from coletores import comum
from coletores.minho_centros import (
    ALGORITMI, CBMA, CIPSI, LAB2PT, descobrir_vinculo, ler_campo, ler_html)
from limpeza import achar_repetidas, descobrir_areas

PAGINAS = Path(__file__).parent / "paginas"
LISTAS = {ALGORITMI: "algoritmi", LAB2PT: "lab2pt", CBMA: "cbma", CIPSI: "cipsi"}
CAMINHOS = {"/open-positions/", "/opportunities", "/opportunities/", "/oportunidades"}


def ler(nome):
    return (PAGINAS / f"{nome}.html").read_text(encoding="utf-8")


def coletar(centro, hoje="2026-12-22", lista=None):
    nome = LISTAS[centro]

    def responder(pedido):
        if pedido.url.path in CAMINHOS:
            return httpx.Response(200, text=ler(nome) if lista is None else lista)
        return httpx.Response(200, text=ler(f"{nome}_vaga"))

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    vagas = centro.coletar(hoje, cliente, pausa=0)
    for vaga in vagas:
        comum.validar(vaga)
    return vagas


def areas(vaga):
    return descobrir_areas(vaga["area"], vaga["titulo"])


def test_algoritmi_espera_a_abertura():
    [vaga] = coletar(ALGORITMI)
    assert vaga["titulo"].endswith("(Ref. APDI_DSD-01_2026)")
    assert (vaga["prazo"], vaga["grau_exigido"]) == ("2026-12-28", "mestrado")
    assert areas(vaga) == ["Ciências exatas e naturais"]
    # a outra bolsa só abre em 28/12
    assert len(coletar(ALGORITMI, "2026-12-28")) == 2


def test_lab2pt_deixa_de_fora_tecnicos_e_chamadas_de_artigos():
    [vaga] = coletar(LAB2PT)
    assert (vaga["data_abertura"], vaga["prazo"]) == ("2026-12-09", "2026-12-23")
    assert areas(vaga) == ["Engenharia e tecnologia", "Humanidades e artes"]
    # em 10/12 também estavam abertas a bolsa de História e a vaga de técnico superior
    assert [v["vinculo"] for v in coletar(LAB2PT, "2026-12-10")] == ["bolsa", "bolsa"]


def test_cbma_em_ingles():
    vagas = coletar(CBMA)
    assert [v["prazo"] for v in vagas] == ["2026-12-28", "2026-12-22", "2026-12-22"]
    assert {v["vinculo"] for v in vagas} == {"bolsa"}
    assert areas(vagas[0]) == ["Engenharia e tecnologia"]


def test_cbma_area_com_o_rotulo_noutra_etiqueta():
    assert ler_campo(ler_html(ler("cbma_vaga2")), {"Scientific Area"}) == "Biological Sciences"


@pytest.mark.parametrize("antes, depois, vinculo", [
    ("25 de novembro a 10", "3 a 10", "bolsa"),
    ("Bolsas de Investigação", "Assistente de investigação", "contrato"),
])
def test_cipsi_outros_formatos(antes, depois, vinculo, monkeypatch):
    original = ler
    monkeypatch.setattr(f"{__name__}.ler", lambda nome: original(nome).replace(antes, depois))
    [vaga] = coletar(CIPSI, "2026-12-10")
    assert (vaga["prazo"], vaga["vinculo"]) == ("2026-12-10", vinculo)


def test_cipsi_marca_aberto_mas_o_prazo_ja_passou():
    assert "Aberto" in ler("cipsi")
    assert coletar(CIPSI) == []
    [vaga] = coletar(CIPSI, "2026-12-10")
    assert vaga["titulo"] == "Bolsas de Investigação (Ref. CIPSI-ID-ICDT-16224-02)"
    assert vaga["prazo"] == "2026-12-10"


@pytest.mark.parametrize("centro", LISTAS, ids=LISTAS.values())
def test_pagina_sem_a_estrutura_conhecida_interrompe(centro):
    with pytest.raises(ValueError, match="Verificar o site"):
        coletar(centro, lista="<html></html>")


@pytest.mark.parametrize("titulo, vinculo", [
    ("Bolsa de interessados (para doutorados)", "contrato"),
    ("Announcement for the award of a Post-Doctoral Research Fellowship", "bolsa"),
    ("Hiring of a doctoral researcher", "contrato"),
    ("Chamada de trabalhos para a Revista PSIAX", ""),
])
def test_vinculo(titulo, vinculo):
    assert descobrir_vinculo(titulo) == vinculo


def test_mesmo_contrato_no_centro_e_no_diario():
    centro = {"id": "cbma-x", "instituicao": "Universidade do Minho", "fonte": "CBMA",
              "titulo": "Hiring of a doctoral researcher (CTTI-PI-54/26-CBMA(1))"}
    diario = centro | {"id": "dr-aviso-1-2026-9", "titulo": "Investigador ― CTTI-PI-54-26-CBMA(1)."}
    portal = centro | {"id": "minho-400", "titulo": "Investigador (Ref. CTTI-PI-54-26-CBMA(1))"}
    assert achar_repetidas([centro, diario]) == {diario["id"]: "cbma-x"}
    assert achar_repetidas([diario, centro, portal]) == {
        "cbma-x": "minho-400", diario["id"]: "minho-400"}
