"""Testes da FCT com partes de páginas salvas em 22/12/2026."""

from pathlib import Path

import httpx
import pytest

from coletores import comum, fct

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"
ABERTOS = (PAGINAS / "fct_abertos.html").read_text(encoding="utf-8")
# Em 22/12 não havia bolsas abertas: esta página é a das bolsas já fechadas.
BOLSAS = (PAGINAS / "fct_bolsas.html").read_text(encoding="utf-8")


def cliente_falso(bolsas):
    def responder(pedido):
        filtros = pedido.url.params
        if "type" not in filtros:
            return httpx.Response(200, text=ABERTOS)
        tem = filtros["type"] == "6" and filtros["paged"] == "1"
        return httpx.Response(200, text=bolsas if tem else "<html></html>")
    return httpx.Client(transport=httpx.MockTransport(responder))


def test_le_bolsas_e_o_prazo_em_imagens():
    vagas = fct.coletar(HOJE, cliente_falso(BOLSAS), pausa=0)
    for vaga in vagas:
        comum.validar(vaga)
    assert len(vagas) == 3
    assert vagas[0]["titulo"] == "Concurso Bolsas de Doutoramento 2026 – Linha de Candidatura Geral"
    assert vagas[0]["prazo"] == "2026-03-31"
    assert vagas[0]["vinculo"] == "bolsa"


def test_zero_bolsas_abertas_e_uma_resposta_valida():
    assert fct.coletar(HOJE, cliente_falso("<html></html>"), pausa=0) == []


def test_filtro_mudado_interrompe():
    with pytest.raises(ValueError, match="filtro 'Bolsas' mudou"):
        fct.conferir_site(ABERTOS.replace(">Bolsas<", ">Outra coisa<"))
