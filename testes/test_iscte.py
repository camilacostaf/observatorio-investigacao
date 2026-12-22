"""Testes do Iscte.

iscte_julho.html vem da cópia de 16/07/2026 no Internet Archive, porque em
22/12/2026 não havia nenhuma vaga aberta. As outras páginas são de 22/12/2026.
"""

from pathlib import Path

import httpx
import pytest

from coletores import comum
from coletores.iscte import CENTROS, UNIVERSIDADE
from limpeza import achar_repetidas, descobrir_areas

PAGINAS = Path(__file__).parent / "paginas"
JULHO = (PAGINAS / "iscte_julho.html").read_text(encoding="utf-8")
DEZEMBRO = (PAGINAS / "iscte_centros.html").read_text(encoding="utf-8")
VAGA = (PAGINAS / "iscte_vaga.html").read_text(encoding="utf-8")


def coletar(portal, lista):
    pedidos = []

    def responder(pedido):
        pedidos.append(pedido)
        return httpx.Response(200, text=lista if pedido.url.path == "/jobs" else VAGA)

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    return portal.coletar("2026-07-16", cliente, pausa=0), pedidos


def test_guarda_so_as_abertas_no_formato_comum():
    vagas, pedidos = coletar(UNIVERSIDADE, JULHO)
    for vaga in vagas:
        comum.validar(vaga)
    assert [v["vinculo"] for v in vagas] == [
        "docência", "docência", "outro", "contrato", "bolsa", "bolsa", "bolsa", "bolsa"]
    primeira = vagas[0]
    assert primeira["id"] == "iscte-769"
    assert primeira["prazo"] == "2026-07-20"
    assert primeira["area"] == "Ciência Política"
    assert primeira["unidade"] == "Departamento de Ciência Política e Políticas Públicas"
    assert primeira["titulo"].endswith("(Ref. Edital n.º 664/2026)")
    assert all(p.headers["Accept-Language"] == "pt-PT" for p in pedidos)


def test_area_que_nao_esta_no_titulo_vem_da_pagina_da_vaga():
    vagas, pedidos = coletar(UNIVERSIDADE, JULHO)
    sociologia = next(v for v in vagas if v["vinculo"] == "contrato")
    assert descobrir_areas(sociologia["area"], sociologia["titulo"]) == ["Ciências sociais"]
    assert vagas[-1]["area"] == "Tecnologias de Informação e Computação"
    # a página da vaga só é aberta quando a área falta
    assert f"/jobs/{sociologia['id'].split('-')[-1]}" not in [p.url.path for p in pedidos]


def test_portal_dos_centros_sem_vagas_abertas_devolve_zero():
    assert coletar(CENTROS, DEZEMBRO)[0] == []


@pytest.mark.parametrize("antes, depois, erro", [
    ("Prazo de candidaturas até", "Submission deadline at", "situação desconhecida"),
    ("Pessoal Docente", "Pessoal Novo", "secção desconhecida"),
    ("card-container", "outro-nome", "nenhum anúncio"),
])
def test_mudanca_no_site_interrompe(antes, depois, erro):
    with pytest.raises(ValueError, match=erro):
        UNIVERSIDADE.ler_lista(JULHO.replace(antes, depois), "2026-07-16")


def test_investigador_na_secao_de_gestao_e_contrato():
    pagina = DEZEMBRO.replace("Candidaturas encerradas a", "Prazo de candidaturas até")
    vagas = CENTROS.ler_lista(pagina, "2026-10-01")
    assert "Assistente de Investigação" in vagas[0]["titulo"]
    assert vagas[0]["vinculo"] == "contrato"


def test_edital_do_diario_e_ligado_a_vaga_do_iscte():
    vaga = UNIVERSIDADE.ler_lista(JULHO, "2026-07-16")[0]
    diario = vaga | {"id": "dr-edital-664-2026-1207000000", "titulo": "Concurso", "fonte": "DR"}
    outro = diario | {"id": "dr-edital-665-2026-1207000001"}
    assert achar_repetidas([vaga, diario, outro]) == {diario["id"]: "iscte-769"}
