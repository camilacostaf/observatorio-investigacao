"""Docentes de Santarém, com a página de 22/12/2026, e a regra partilhada com a Guarda."""

from pathlib import Path

import pytest

from coletores import comum, politecnica_guarda
from coletores import politecnica_santarem_docentes as docentes

PAGINA = (Path(__file__).parent / "paginas" / "upsantarem_docentes.html").read_text(
    encoding="utf-8")
HOJE = "2026-12-22"
TITULO = "Candidatura à atribuição do Título de Especialista"


def test_titulo_de_especialista_nao_e_vaga():
    assert docentes.ler_lista(PAGINA, HOJE) == []


def test_professor_entra_como_docencia():
    # Não havia docentes abertos: trocamos só o título da página real.
    [vaga] = docentes.ler_lista(PAGINA.replace(TITULO, "Professor Adjunto, Zootecnia"), HOJE)
    comum.validar(vaga)
    assert (vaga["id"], vaga["vinculo"], vaga["prazo"]) == (
        "upsantarem-rh-101", "docência", "2028-03-04")
    assert vaga["instituicao"] == "Universidade Politécnica de Santarém"
    assert vaga["link_oficial"].startswith("https://recrutamento.ipsantarem.pt/")


def test_bolsa_de_investigacao_vem_da_outra_pagina():
    assert docentes.ler_lista(PAGINA.replace(TITULO, "Bolsa de Investigação"), HOJE) == []


@pytest.mark.parametrize("titulo, vinculo", [
    ("Bolsa de recrutamento de docentes", "docência"),
    ("Bolsa de investigação para mestre", "bolsa")])
def test_bolsa_de_recrutamento_nao_e_bolsa(titulo, vinculo):
    [vaga] = politecnica_guarda.ler_lista(PAGINA.replace(TITULO, titulo), HOJE)
    assert vaga["vinculo"] == vinculo


def test_pagina_diferente_interrompe():
    with pytest.raises(ValueError):
        docentes.ler_lista("<p>Site em manutenção</p>", HOJE)
