"""Testes do coletor do Porto com páginas salvas em 22/12/2026, sem internet."""

from pathlib import Path

import httpx
import pytest

from coletores import porto

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"


def pagina(numero):
    return (PAGINAS / f"porto_{numero}.html").read_text(encoding="utf-8")


def cliente_falso(responder):
    """Um httpx.Client que responde com o que mandamos, sem sair do computador."""
    return httpx.Client(transport=httpx.MockTransport(responder))


def site_salvo(pedido):
    return httpx.Response(200, text=pagina(pedido.url.params["page"]))


def test_le_todas_as_vagas_da_pagina():
    procedimentos, _, paginacao = porto.ler_pagina(pagina(1))
    assert len(procedimentos) == 30
    assert paginacao["total_pages"] == 2


def test_converte_para_o_formato_comum():
    procedimentos, rotulos, _ = porto.ler_pagina(pagina(1))
    vaga = porto.converter(procedimentos[0], rotulos, HOJE)
    assert list(vaga) == porto.CAMPOS
    assert vaga["id"] == "porto-di9seyl4ilo9erms"
    assert vaga["titulo"] == "BOLS-FEUP-26-112 - Bolsa de investigação: Engenharia Química"
    assert vaga["unidade"] == "Faculdade de Engenharia da Universidade do Porto"
    assert vaga["vinculo"] == "bolsa"
    assert (vaga["data_abertura"], vaga["prazo"]) == ("2026-12-22", "2027-01-12")


def test_tipo_novo_fica_a_confirmar():
    procedimentos, rotulos, _ = porto.ler_pagina(pagina(1))
    vaga = porto.converter({**procedimentos[0], "type_key": "novo"}, rotulos, HOJE)
    assert vaga["vinculo"] == "a confirmar"


def test_vaga_repetida_conta_uma_vez_e_diferenca_gera_aviso(capsys):
    # As páginas salvas são o caso real: 30 + 19 vagas, uma delas repetida,
    # e o site já anunciava 49.
    vagas = porto.coletar(cliente_falso(site_salvo), HOJE, pausa=0, pausa_para_reler=0)
    assert len(vagas) == len({v["id"] for v in vagas}) == 48
    assert "anuncia 49 vagas, mas lemos 48" in capsys.readouterr().err


def test_zero_vagas_avisa(monkeypatch):
    vazio = ([], {}, {"total_pages": 1, "total_items": 0})
    monkeypatch.setattr(porto, "ler_pagina", lambda html: vazio)
    with pytest.raises(RuntimeError, match="zero vagas"):
        porto.coletar(cliente_falso(site_salvo), HOJE, pausa=0, pausa_para_reler=0)


def test_site_fora_do_ar_interrompe():
    with pytest.raises(httpx.HTTPStatusError):
        porto.coletar(cliente_falso(lambda pedido: httpx.Response(503)), HOJE, pausa=0, pausa_para_reler=0)


def test_pagina_sem_dados_interrompe():
    with pytest.raises(ValueError, match="site deve ter mudado"):
        porto.ler_pagina("<html></html>")


def test_segunda_leitura_recupera_a_vaga_que_faltou(monkeypatch):
    leituras = [(["a"], 2), (["a", "b"], 2)]
    monkeypatch.setattr(porto, "percorrer_paginas", lambda *_: leituras.pop(0))
    vagas = porto.coletar(cliente_falso(site_salvo), HOJE, pausa_para_reler=0)
    assert vagas == ["a", "b"]
