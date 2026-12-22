"""Testes do IHC com partes das páginas de 22/12/2026."""

from pathlib import Path

import httpx
import pytest

from coletores import comum, ihc

PAGINAS = Path(__file__).parent / "paginas"
LISTA = (PAGINAS / "ihc.html").read_text(encoding="utf-8")
VAGA = (PAGINAS / "ihc_vaga.html").read_text(encoding="utf-8")


def coletar(hoje, lista=LISTA, vaga=VAGA):
    def responder(pedido):
        return httpx.Response(200, text=lista if pedido.url.path == "/oportunidades/" else vaga)
    return ihc.coletar(hoje, httpx.Client(transport=httpx.MockTransport(responder)), pausa=0)


def test_le_a_vaga_ate_o_ultimo_dia():
    [vaga] = coletar("2026-10-30")
    comum.validar(vaga)
    assert vaga["titulo"] == "Investigador/a Júnior — Projecto PETROSINES"
    assert (vaga["prazo"], vaga["vinculo"], vaga["area"]) == ("2026-10-30", "contrato", "História")
    assert vaga["instituicao"] == "Universidade Nova de Lisboa"


def test_vaga_vencida_que_continua_na_lista_fica_de_fora():
    assert coletar("2026-10-31") == []


def test_vaga_divulgada_de_outra_instituicao():
    [vaga] = coletar("2026-10-30", vaga=VAGA.replace("NOVA FCSH", "Universidade de Évora"))
    assert (vaga["instituicao"], vaga["unidade"]) == ("Universidade de Évora", "")


def test_outro_formato_de_prazo():
    [vaga] = coletar("2026-05-13", LISTA.replace("Prazo: 30 Outubro", "Prazo (IHC): 1 Junho"))
    assert vaga["prazo"] == "2026-06-01"


@pytest.mark.parametrize("lista", ["<html></html>", LISTA.replace("Prazo: 30", "Até 30")])
def test_mudanca_no_site_interrompe(lista):
    with pytest.raises(ValueError):
        coletar("2026-10-01", lista)
