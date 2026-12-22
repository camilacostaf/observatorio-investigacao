"""A regra comum: que contratos dos centros são de investigação."""

from pathlib import Path

import pytest

from coletores import inesc_tec
from coletores.apply import descobrir_vinculo
from coletores.comum import DE_INVESTIGACAO

PAGINAS = Path(__file__).parent / "paginas"


@pytest.mark.parametrize("titulo, esperado", [
    ("Assistente de Investigação (tempo parcial)", True),
    ("2 assistentes de investigação", True),
    ("Research Assistant - Digital Health", True),
    ("Junior Researcher", True),
    ("Investigador(a) Auxiliar", True),
    ("Assistente Técnico", False),
    ("Assistente Operacional", False),
    ("Administrative Assistant", False),
    ("Gestor de Projeto", False),
    ("Lab Technician", False)])
def test_assistente_de_investigacao_entra_e_os_outros_nao(titulo, esperado):
    assert bool(DE_INVESTIGACAO.search(titulo)) == esperado


def test_inesc_tec_assistente_e_contrato():
    pagina = (PAGINAS / "inesc_tec.html").read_text(encoding="utf-8")
    pagina = pagina.replace("Investigação (BI)", "Assistente de Investigação")
    _, vaga = inesc_tec.ler_vaga(pagina, "https://inesctec.pt/x/AE2026-0001", "2026-12-22")
    assert vaga["vinculo"] == "contrato"


@pytest.mark.parametrize("tipo, vinculo", [
    ("Investigador de nível inicial", "contrato"),  # tipo que existe em Coimbra
    ("Investigadores Termo", "contrato"), ("Corpo Técnico", "outro")])
def test_apply_investigador_no_singular(tipo, vinculo):
    assert descobrir_vinculo(tipo) == vinculo
