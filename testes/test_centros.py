"""Testes dos centros INESC TEC, INESC-ID, i3S, GIMM e IEETA (22/12/2026)."""

from pathlib import Path

import httpx
import pytest

from coletores import comum, gimm, i3s, ieeta, inesc_id, inesc_tec
from limpeza import descobrir_areas

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"
VAGA_TEC = "https://inesctec.pt/pt-PT/junte-se-a-nos/oportunidades/AE2026-0395"


def ler(nome):
    return (PAGINAS / nome).read_text(encoding="utf-8")


def test_inesc_tec_vaga_sem_o_orientador():
    aberta, vaga = inesc_tec.ler_vaga(ler("inesc_tec.html"), VAGA_TEC, HOJE)
    comum.validar(vaga)
    assert aberta
    assert vaga["titulo"] == (
        "Bolsa de Investigação (BI), Robótica e Sistemas Autónomos (Ref. AE2026-0395)")
    assert (vaga["data_abertura"], vaga["prazo"]) == ("2026-12-17", "2027-01-05")
    assert "NOME RETIRADO" not in str(vaga)


def test_inesc_tec_vencida_por_abrir_e_gestao():
    pagina = ler("inesc_tec.html")
    assert inesc_tec.ler_vaga(pagina, VAGA_TEC, "2027-01-06") == (False, None)
    assert inesc_tec.ler_vaga(pagina, VAGA_TEC, "2026-12-16") == (True, None)
    gestor = pagina.replace("Investigação (BI)", "Gestor de Projeto")
    assert inesc_tec.ler_vaga(gestor, VAGA_TEC, HOJE) == (True, None)


def simular_tec(abertas, total=200):
    """Um INESC TEC de mentira: só as vagas com estes números estão abertas."""
    visitadas = []

    def responder(pedido):
        if pedido.url.path.endswith("sitemap.xml"):
            return httpx.Response(200, text="".join(
                f'<x href="{VAGA_TEC[:-4]}{n:04}"/>' for n in range(1, total + 1)))
        numero = int(pedido.url.path[-4:])
        visitadas.append(numero)
        pagina = ler("inesc_tec.html")
        if numero not in abertas:
            pagina = pagina.replace("5 de janeiro de 2027", "18 de dezembro de 2026")
        return httpx.Response(200, text=pagina)

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    return inesc_tec.coletar(HOJE, cliente, pausa=0), visitadas


def test_inesc_tec_para_depois_de_45_vencidas_seguidas():
    vagas, visitadas = simular_tec({200, 180})
    assert [v["id"] for v in vagas] == ["inesctec-ae2026-0200", "inesctec-ae2026-0180"]
    assert visitadas[-1] == 135  # as 45 que vêm depois da última aberta


def test_inesc_tec_nunca_passa_do_maximo():
    _, visitadas = simular_tec(set(range(1, 201)))
    assert len(visitadas) == inesc_tec.MAXIMO_DE_PAGINAS


def test_inesc_id(capsys):
    vagas = inesc_id.ler_lista(ler("inesc_id.html"), HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    assert len(vagas) == 5  # eram 6, com um contrato de gestão de comunicação
    assert vagas[0]["titulo"] == (
        "Bolsa de Investigação, projeto DIG-Flex – Refª 2023.18381.ICDT (Ref. BI|2026/977)")
    # O site indicava o ano 4216: fica vazio, e o aviso aparece no registro.
    assert vagas[-1]["prazo"] == ""
    assert "prazo impossível (4216-05-30)" in capsys.readouterr().err


def test_inesc_id_contagem_diferente_interrompe():
    with pytest.raises(ValueError, match="Verificar o site"):
        inesc_id.ler_lista(ler("inesc_id.html").replace("Positions: 6", "Positions: 9"), HOJE)


def test_i3s_so_investigacao():
    vagas = i3s.ler_lista(ler("i3s.html"), HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    # Eram 18: 6 de gestão ou técnicas, e 1 bolsa que só abre no dia 23.
    assert len(vagas) == len({v["id"] for v in vagas}) == 11
    assert [v["vinculo"] for v in vagas].count("contrato") == 2
    assert next(v for v in vagas if v["unidade"] == "IBMC")["prazo"] == "2026-12-31"
    assert len(i3s.ler_lista(ler("i3s.html"), "2026-12-23")) == 12


def test_ieeta():
    vagas = ieeta.ler_lista(ler("ieeta.html"), HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    assert [(v["id"], v["prazo"]) for v in vagas] == [
        ("ieeta-2026-41", "2026-12-23"), ("ieeta-2026-42", "2026-12-31")]
    antigas = ieeta.ler_lista(ler("ieeta.html"), "2026-08-01")
    assert next(v for v in antigas if v["id"] == "ieeta-2026-34")["area"] == (
        "Communication Sciences and Technologies")


def test_gimm_sem_prazo_fica_de_fora():
    vagas, sem_prazo = gimm.ler_lista(ler("gimm.html"), HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    assert [v["prazo"] for v in vagas] == ["2026-12-30", "2027-01-07"]
    assert sem_prazo == 14


@pytest.mark.parametrize("ler_lista", [
    inesc_id.ler_lista, i3s.ler_lista, ieeta.ler_lista, gimm.ler_lista])
def test_pagina_diferente_interrompe(ler_lista):
    with pytest.raises(ValueError, match="Verificar o site"):
        ler_lista("<p>Novo portal</p>", HOJE)


@pytest.mark.parametrize("area, esperada", [
    ("Bioengineering", ["Engenharia e tecnologia"]),
    ("Neurosciences - Neurology", ["Ciências médicas e da saúde"]),
    ("Engenharia de Sistemas e Gestão Industrial", ["Engenharia e tecnologia"]),
    ("Communication Sciences and Technologies", ["Ciências sociais"]),
])
def test_areas_em_ingles(area, esperada):
    assert descobrir_areas(area, "") == esperada
