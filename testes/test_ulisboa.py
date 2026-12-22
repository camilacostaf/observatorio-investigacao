"""Testes da Universidade de Lisboa e do Técnico com páginas de 22/12/2026."""

from pathlib import Path

import httpx
import pytest

from coletores import comum, tecnico, ulisboa
from limpeza import achar_repetidas, descobrir_areas

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"
TECNICO = (PAGINAS / "tecnico.html").read_text(encoding="utf-8")


def coletar(paginas=1):
    pedidos = []

    def responder(pedido):
        nome, numero = pedido.url.path.split("-")[-1], int(pedido.url.params["page"])
        pedidos.append((nome, numero))
        html = (PAGINAS / f"ulisboa_{nome}.html").read_text(encoding="utf-8")
        seguinte = f'<a href="?page={numero + 1}">' if numero + 1 < paginas else ""
        return httpx.Response(200, text=html + seguinte)

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    vagas = ulisboa.coletar(HOJE, cliente, pausa=0)
    for vaga in vagas:
        comum.validar(vaga)
    return vagas, pedidos


def test_ulisboa_guarda_so_as_abertas():
    vagas, _ = coletar()
    assert all(v["prazo"] >= HOJE for v in vagas)
    assert {v["vinculo"] for v in vagas} == {"docência"}  # as outras listas só têm encerradas
    primeira = vagas[0]
    assert primeira["titulo"] == (
        "Concurso para recrutamento de um professor auxiliar, na área disciplinar de Estudos "
        "de Literatura, Arte e Cultura (Ref. Edital n.º 1606/2026)")
    assert (primeira["unidade"], primeira["prazo"]) == ("Faculdade de Letras", "2027-02-03")


def test_ulisboa_segue_as_paginas():
    vagas, pedidos = coletar(paginas=3)
    assert [n for nome, n in pedidos if nome == "docentes"] == [0, 1, 2]
    assert len(vagas) == len({v["id"] for v in vagas})


@pytest.mark.parametrize("html", ["<html></html>", None])
def test_ulisboa_mudanca_interrompe(html):
    html = html or (PAGINAS / "ulisboa_docentes.html").read_text(
        encoding="utf-8").replace("Data Limite", "Prazo")
    cliente = httpx.Client(transport=httpx.MockTransport(lambda p: httpx.Response(200, text=html)))
    with pytest.raises(ValueError, match="Verificar o site"):
        ulisboa.coletar(HOJE, cliente, pausa=0)


@pytest.mark.parametrize("area, esperadas", [
    ("Ciências Documentais", ["Ciências sociais"]),
    ("Dados e Sistemas Inteligentes", ["Ciências exatas e naturais"]),
    ("Ciência e Tecnologia da Programação", ["Ciências exatas e naturais"]),
    ("Eletrónica do Departamento de Engenharia Eletrotécnica e de Computadores",
     ["Engenharia e tecnologia"]),
    ("Estudos Ingleses ou de Estudos Norte-Americanos", ["Humanidades e artes"]),
])
def test_areas_lidas_do_titulo(area, esperadas):
    titulo = f"Concurso para um professor, na área disciplinar de {area} (Ref. Edital n.º 1/2026)"
    assert descobrir_areas("a confirmar", titulo) == esperadas


def test_ato_do_diario_e_ligado_a_ulisboa():
    vaga = coletar()[0][0]
    aviso = vaga | {"id": "ulisboa-x", "titulo": "Investigador (Ref. Aviso n.º 25721/2026/2)"}
    diario = [vaga | {"id": i, "titulo": "Concurso", "fonte": "DR"} for i in (
        "dr-edital-1606-2026-1207000001", "dr-aviso-extrato-25721-2026-1207000002",
        "dr-aviso-1606-2026-1207000003")]
    assert achar_repetidas([vaga, aviso, *diario]) == {
        "dr-edital-1606-2026-1207000001": vaga["id"],
        "dr-aviso-extrato-25721-2026-1207000002": "ulisboa-x"}


def test_tecnico_so_o_que_ja_abriu_e_sem_nomes():
    [vaga] = tecnico.ler_bolsas(TECNICO, HOJE)
    comum.validar(vaga)
    assert vaga["id"] == "ist-2026-bl234"
    assert vaga["titulo"] == (
        "Bolsa de Iniciação à Investigação: Projecto EcoRemove (Ref. IST 2026 BL234)")
    assert vaga["prazo"] == "2026-12-24"
    amanha = tecnico.ler_bolsas(TECNICO, "2026-12-23")
    assert len(amanha) == 6
    assert not any("nome retirado" in str(v) for v in amanha)


def test_tecnico_coluna_mudada_interrompe():
    with pytest.raises(ValueError, match="Verificar o site"):
        tecnico.ler_bolsas(TECNICO.replace("Responsável", "Contacto"), HOJE)
