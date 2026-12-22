"""Testes do CECS com notícias reais de 2026."""

import json
from datetime import date
from pathlib import Path

import httpx
import pytest

from coletores import cecs, comum
from limpeza import descobrir_areas

NOTICIAS = json.loads(
    (Path(__file__).parent / "paginas" / "cecs.json").read_text(encoding="utf-8"))


def ler(hoje, noticias=NOTICIAS):
    vagas = cecs.ler_noticias(noticias, hoje)
    for vaga in vagas:
        comum.validar(vaga)
    return {v["id"]: v for v in vagas}


def test_prazo_em_janeiro_de_uma_noticia_de_dezembro_e_do_ano_seguinte():
    vagas = ler("2026-12-22")
    assert list(vagas) == ["cecs-26161"]
    vaga = vagas["cecs-26161"]
    assert (vaga["data_abertura"], vaga["prazo"]) == ("2026-12-21", "2027-01-20")
    assert vaga["vinculo"] == "bolsa"
    assert vaga["area"] == "Ciências Sociais"


def test_bolsa_de_interessados_e_contrato():
    vaga = ler("2026-03-01")["cecs-25005"]
    assert (vaga["prazo"], vaga["vinculo"]) == ("2026-03-11", "contrato")
    assert vaga["area"] == "Estudos culturais e Psicologia Social"


def test_varias_areas():
    vaga = ler("2026-01-20")["cecs-24686"]
    assert set(descobrir_areas(vaga["area"], vaga["titulo"])) == {
        "Ciências sociais", "Engenharia e tecnologia", "Humanidades e artes"}


@pytest.mark.parametrize("texto, prazo", [
    (", entre 2 e 22 de setembro , um concurso", "2026-09-22"),
    (", até 3 de fevereiro de 2027, um concurso", "2027-02-03"),
    (" um concurso", ""),
])
def test_formatos_de_prazo(texto, prazo):
    assert cecs.ler_prazo(texto, date(2026, 9, 1)) == prazo


def test_sem_prazo_fica_vazio_e_some_depois_de_30_dias():
    noticia = json.loads(json.dumps(NOTICIAS[0]).replace("at\\u00e9 20 de janeiro", "em breve"))
    assert ler("2026-12-22", [noticia])["cecs-26161"]["prazo"] == ""
    assert ler("2027-02-01", [noticia]) == {}


def test_noticia_que_nao_e_vaga_fica_de_fora():
    noticia = NOTICIAS[0] | {
        "title": {"rendered": "Chamada de artigos"},
        "content": {"rendered": "<p>Encontra-se aberta, até 20 de janeiro, a chamada.</p>"}}
    assert ler("2026-12-22", [noticia]) == {}


def test_lista_vazia_interrompe():
    cliente = httpx.Client(transport=httpx.MockTransport(lambda p: httpx.Response(200, json=[])))
    with pytest.raises(ValueError, match="nenhuma notícia"):
        cecs.coletar("2026-12-22", cliente, pausa=0)
