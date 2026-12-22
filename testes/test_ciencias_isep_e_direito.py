"""Testes de Ciências, do ISEP e do Lisbon Public Law, com páginas de 22/12/2026."""

from pathlib import Path

import httpx
import pytest

from coletores import ciencias, comum, isep, lisbon_public_law
from limpeza import descobrir_areas

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"


def ler(nome):
    return (PAGINAS / nome).read_text(encoding="utf-8")


def test_ciencias():
    vagas = ciencias.ler_lista(ler("ciencias.html"), HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    # O 5451 e o 5450 só abrem dia 28. O 5421 a 5423 são docentes, do portal central.
    assert [(v["id"], v["vinculo"]) for v in vagas] == [
        ("ciencias-5449", "contrato"), ("ciencias-5448", "bolsa"),
        ("ciencias-5447", "contrato"), ("ciencias-5446", "bolsa"), ("ciencias-5435", "bolsa")]
    assert vagas[1]["titulo"] == (
        "Bolsa de Iniciação à Investigação (BII) para Estudante, projeto REFRACT")
    assert vagas[1]["area"] == "Física"
    assert (vagas[1]["data_abertura"], vagas[1]["prazo"]) == ("2026-12-18", "2027-01-06")


def test_ciencias_titulo_em_maiusculas_e_referencia():
    vaga = {v["id"]: v for v in ciencias.ler_lista(ler("ciencias.html"), "2026-12-10")}[
        "ciencias-5444"]
    assert vaga["titulo"] == "Bolsa de investigação para mestrando (Ref. BI-MESTRANDO-I2DT-7)"
    assert vaga["area"] == "a confirmar"


def test_ciencias_divulgacao_de_documentos_nao_e_vaga():
    pagina = ler("ciencias.html").replace("Abertura de Concurso", "Divulgação de Documentos")
    assert ciencias.ler_lista(pagina, HOJE) == []


def test_ciencias_le_todas_as_paginas_sem_repetir():
    pedidas = []

    def responder(pedido):
        pedidas.append(pedido.url.params["page"])
        return httpx.Response(200, text=ler("ciencias.html"))

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    assert len(ciencias.coletar(HOJE, cliente, pausa=0)) == 5
    assert pedidas == ["1", "2", "3", "4", "5", "6"]


def test_isep():
    vagas = isep.ler_lista(ler("isep.html"), HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    assert len(vagas) == len({v["id"] for v in vagas}) == 10
    assert vagas[0]["titulo"] == "Bolsa de Investigação (BSc), projeto REMO"
    assert vagas[0]["prazo"] == "2027-01-06"
    assert vagas[3]["prazo"] == "2026-12-30"  # o anúncio não diz o ano
    assert vagas[9]["id"] == "isep-gecad-raicc-2026-02"  # sem o "(1)" do arquivo


@pytest.mark.parametrize("dia, mes, hoje, esperado", [
    ("30", "junho", "2026-12-22", "2026-06-30"),  # já passou: não é o próximo junho
    ("5", "janeiro", "2026-12-22", "2027-01-05"),
    ("30", "dezembro", "2027-01-02", "2026-12-30")])
def test_isep_prazo_sem_ano(dia, mes, hoje, esperado):
    assert isep.ler_prazo(dia, mes, None, hoje) == esperado


def test_isep_sem_bolsas_e_zero():
    pagina = ler("isep.html").split('<div class="content-text-body">')[0]
    assert isep.ler_lista(pagina + '<div class="content-text-body"></div>', HOJE) == []


def test_lisbon_public_law():
    vagas = lisbon_public_law.ler_lista(ler("lpl.html"), "2026-07-01")
    for vaga in vagas:
        comum.validar(vaga)
    assert [(v["id"], v["vinculo"], v["prazo"]) for v in vagas] == [
        ("lpl-11452", "bolsa", "2026-07-10"), ("lpl-11425", "contrato", "2026-07-06")]
    assert descobrir_areas(vagas[0]["area"], vagas[0]["titulo"]) == ["Ciências sociais"]


def test_lisbon_public_law_lista_de_consultores_nao_e_bolsa():
    # "Bolsa de Jovens Investigadores", aberta até 10/01/2027, é uma lista de interessados.
    assert "Bolsa de Jovens Investigadores" in ler("lpl.html")
    assert lisbon_public_law.ler_lista(ler("lpl.html"), HOJE) == []


@pytest.mark.parametrize("coletor", [ciencias, isep, lisbon_public_law])
def test_pagina_diferente_interrompe(coletor):
    with pytest.raises(ValueError):
        coletor.ler_lista("<html><body>Em manutenção</body></html>", HOJE)


@pytest.mark.parametrize("area, esperada", [
    ("ENGINEERING", "Engenharia e tecnologia"),
    ("Planetas, Estrelas, Galáxias, Cosmologia", "Ciências exatas e naturais"),
    ("Oceanography", "Ciências exatas e naturais")])
def test_areas_do_portal_de_ciencias(area, esperada):
    assert descobrir_areas(area, "") == [esperada]
