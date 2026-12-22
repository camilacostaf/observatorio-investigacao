"""Testes dos Açores, de Évora e da Universidade Aberta com páginas de 22/12/2026."""

import json
from pathlib import Path

import httpx
import pytest

from coletores import comum, uac, uevora
from coletores.apply import ABERTA, Apply
from gerar_site import separar_titulo
from limpeza import achar_repetidas, descobrir_areas

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"
UAC = (PAGINAS / "uac.html").read_text(encoding="utf-8")
EVORA = (PAGINAS / "uevora.html").read_text(encoding="utf-8")
BUSCA = json.loads((PAGINAS / "uevora.json").read_text(encoding="utf-8"))
UAB = (PAGINAS / "apply_aberta.html").read_text(encoding="utf-8")


def test_acores_le_so_os_abertos(capsys):
    vagas = {v["id"]: v for v in uac.ler_concursos(UAC, HOJE)}
    for vaga in vagas.values():
        comum.validar(vaga)
    assert set(vagas) == {
        "uac-edital-1532-2026", "uac-edital-1531-2026", "uac-edital-1475-2026"}
    angra = vagas["uac-edital-1532-2026"]
    assert angra["titulo"] == ("Professor Coordenador na área científica de Enfermagem "
                               "(Ref. Edital n.º 1532/2026)")
    assert (angra["cidade"], angra["prazo"]) == ("Angra do Heroísmo", "2027-01-18")
    assert descobrir_areas(angra["area"], angra["titulo"]) == ["Ciências médicas e da saúde"]


def test_acores_prazo_impossivel_fica_vazio_e_avisa(capsys):
    # Publicado em novembro de 2026 com prazo em "05 de janeiro de 2026".
    [vaga] = [v for v in uac.ler_concursos(UAC, HOJE) if "Serviço Social" in v["titulo"]]
    assert vaga["prazo"] == ""
    assert "prazo impossível" in capsys.readouterr().err


def test_acores_depois_do_prazo_nao_ha_enfermagem():
    # A etiqueta "abertas" pode ficar esquecida: aí vale a data.
    assert not any("Enfermagem" in v["titulo"] for v in uac.ler_concursos(UAC, "2027-01-19"))


def test_acores_bolsa_e_investigador():
    vagas = {v["vinculo"]: v for v in uac.ler_concursos(
        UAC.replace("(Terminado)", "").replace("(terminado)", ""), "2026-12-10")}
    assert vagas["bolsa"]["id"].startswith("uac-aviso-n-o-29-2026")
    assert vagas["contrato"]["titulo"].startswith("Investigador Doutorado Nível Inicial")
    assert not any("Técnico" in v["titulo"] for v in vagas.values())


def test_acores_mudancas_interrompem():
    with pytest.raises(ValueError, match="Verificar o site"):
        uac.ler_concursos("<html></html>", HOJE)
    with pytest.raises(ValueError, match="formato desconhecido"):
        uac.ler_concursos(UAC.replace("18 de janeiro de 2027", "18/01/2027"), HOJE)


def test_acores_ligados_ao_diario():
    vaga = uac.ler_concursos(UAC, HOJE)[0]
    numero = vaga["id"].removeprefix("uac-edital-")
    diario = vaga | {"id": f"dr-edital-{numero}-1207000001", "titulo": "x", "fonte": "DR"}
    assert achar_repetidas([vaga, diario]) == {diario["id"]: vaga["id"]}


def test_evora_faz_os_dois_pedidos_da_pagina():
    pedidos = []

    def responder(pedido):
        pedidos.append(pedido)
        if pedido.method == "GET":
            return httpx.Response(200, text=EVORA)
        return httpx.Response(200, json=BUSCA)

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    [vaga] = uevora.coletar(HOJE, cliente, pausa=0)
    comum.validar(vaga)
    assert b"id_canal=108" in pedidos[1].content
    assert b"data_inicial=2026-12-22" in pedidos[1].content
    assert vaga["titulo"] == "Bolsa de Investigação para Licenciado – 1 vaga- EMISSPIG+"
    assert (vaga["unidade"], vaga["vinculo"]) == ("MED", "bolsa")
    assert (vaga["data_abertura"], vaga["prazo"]) == ("2026-12-07", "2026-12-31")


def test_evora_zero_e_falhas():
    vazia = {"result": {"data": [], "state": 0}, "finalparams": {"total_count": "0"}}
    assert uevora.ler_resposta(vazia, HOJE) == []
    with pytest.raises(ValueError, match="anuncia 3"):
        uevora.ler_resposta(vazia | {"finalparams": {"total_count": "3"}}, HOJE)
    with pytest.raises(ValueError, match="Verificar o site"):
        uevora.montar_busca("<html></html>", HOJE)


def test_aberta_usa_o_apply():
    cliente = httpx.Client(transport=httpx.MockTransport(lambda p: httpx.Response(200, text=UAB)))
    [vaga] = ABERTA.coletar(HOJE, cliente, pausa=0)
    comum.validar(vaga)
    assert (vaga["vinculo"], vaga["prazo"]) == ("docência", "2027-01-12")
    assert separar_titulo(vaga["titulo"]) == (
        "DOC-UAb-26-2", "Professor Catedrático", "Ciências Sociais")


def test_zero_no_apply_so_e_aceito_na_aberta(monkeypatch):
    monkeypatch.setattr(Apply, "percorrer_paginas", lambda *_: ([], 0))
    assert ABERTA.coletar(HOJE, httpx.Client(), pausa=0) == []
    with pytest.raises(RuntimeError, match="zero vagas"):
        Apply("x", "X", "X", "https://x").coletar(HOJE, httpx.Client(), pausa=0)
