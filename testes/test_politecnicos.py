"""Testes de Leiria e das politécnicas de Lisboa e Coimbra com páginas de 22/12/2026."""

from pathlib import Path

import httpx
import pytest

from coletores import comum, leiria, politecnica_coimbra as upc, politecnica_lisboa as upl
from limpeza import achar_repetidas, descobrir_areas

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"


def ler(nome):
    return (PAGINAS / f"{nome}.html").read_text(encoding="utf-8")


def cliente_que_responde(funcao):
    return httpx.Client(transport=httpx.MockTransport(
        lambda pedido: httpx.Response(200, text=funcao(pedido))))


def test_leiria_nao_conta_duas_vezes_a_mesma_bolsa():
    # A lista de investigadores repete uma bolsa: aqui repetimos a lista inteira.
    vagas = leiria.coletar(HOJE, cliente_que_responde(
        lambda p: ler("leiria_docentes" if p.url.path.endswith("docentes")
                      else "leiria_bolseiros")), pausa=0)
    for vaga in vagas:
        comum.validar(vaga)
    assert len(vagas) == 5
    assert {v["vinculo"] for v in vagas} == {"bolsa"}
    assert (vagas[0]["data_abertura"], vagas[0]["prazo"]) == ("2026-12-17", "2027-01-07")


def test_leiria_zero_por_escrito_e_pagina_trocada():
    assert leiria.ler_lista(ler("leiria_docentes"), "docentes", HOJE) == []
    with pytest.raises(ValueError, match="Verificar o site"):
        leiria.ler_lista("<html></html>", "docentes", HOJE)


def test_lisboa_docentes_so_com_prazo():
    [vaga], sem_prazo = upl.ler_lista(ler("upl_docentes"), "docência", HOJE)
    comum.validar(vaga)
    assert vaga["titulo"].endswith("para o Departamento de Matemática (Ref. 11386/2026)")
    assert (vaga["area"], vaga["prazo"]) == ("Matemática", "2027-02-04")
    assert vaga["unidade"] == "Instituto Superior de Engenharia de Lisboa"
    assert sem_prazo == 5


def test_lisboa_bolsa_tem_todas_as_areas():
    vagas, _ = upl.ler_lista(ler("upl_bolsas"), "bolsa", HOJE)
    assert len(vagas) == 2
    assert descobrir_areas(vagas[0]["area"], vagas[0]["titulo"]) == [
        "Ciências médicas e da saúde", "Ciências sociais"]


def test_lisboa_sem_a_coluna_do_prazo_interrompe():
    with pytest.raises(ValueError, match="Verificar o site"):
        upl.ler_lista(ler("upl_bolsas").replace("limite-de-candidatura-vaga", "x"), "bolsa", HOJE)


def test_coimbra_docentes():
    vagas = upc.ler_lista(ler("upc_docentes"), "pessoal-docente", HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    assert len(vagas) == 4
    primeira = vagas[0]
    assert primeira["id"] == "upc-prpd-4-2026-2026-11-25"
    assert primeira["titulo"].startswith("Dois postos de trabalho para Professor Adjunto, setor")
    assert primeira["titulo"].endswith("(Ref. Edital n.º 1505/2026)")
    assert (primeira["unidade"], primeira["prazo"]) == ("ISCAC", "2027-01-11")
    assert descobrir_areas("a confirmar", vagas[1]["titulo"]) == ["Ciências sociais"]
    assert descobrir_areas("a confirmar", vagas[3]["titulo"]) == ["Ciências exatas e naturais"]


def test_coimbra_bolsas_e_titulo_sem_financiador():
    # Em 21/12 havia uma bolsa aberta; no dia seguinte já não.
    [vaga] = upc.ler_lista(ler("upc_bolseiros"), "bolseiros", "2026-12-21")
    assert vaga["id"] == "upc-prbi-30-2026-2026-12-07"
    assert "CRIARTE" in vaga["titulo"] and "financiado" not in vaga["titulo"]
    assert vaga["titulo"].endswith("(Ref. PRBI/30/2026)")
    assert upc.ler_lista(ler("upc_bolseiros"), "bolseiros", HOJE) == []


def test_coimbra_revogado_e_codigo_com_travessao():
    html = ler("upc_bolseiros")
    revogado = html.replace("Prazo para", "Foi revogado o ato de abertura. Prazo para", 1)
    assert upc.ler_lista(revogado, "bolseiros", "2026-12-21") == []
    com_travessao = '<div class="text-editor"><p>Código Concurso – PRBI/19/2025:</p></div>'
    assert upc.separar_concursos(com_travessao)[0]["codigo"] == "PRBI/19/2025"


@pytest.mark.parametrize("texto, esperado", [
    ("candidaturas decorre de 13/11 a 30/12/2026", ("2026-11-13", "2026-12-30")),
    ("candidaturas de 10/12 a 05/01/2027", ("2026-12-10", "2027-01-05")),
    ("candidaturas de 09 /10/2026 a 22/10/2026", ("2026-10-09", "2026-10-22")),
    ("candidaturas decorre entre 16/09/2025 e 29/09/2025", ("2025-09-16", "2025-09-29")),
    ("Prazo para o júri reunir – 28/05 a 10/07", None),
])
def test_coimbra_periodos(texto, esperado):
    assert upc.ler_periodo(texto) == esperado


def test_coimbra_mudanca_interrompe_e_liga_ao_diario():
    with pytest.raises(ValueError, match="Verificar o site"):
        upc.ler_lista("<html></html>", "bolseiros", HOJE)
    vaga = upc.ler_lista(ler("upc_docentes"), "pessoal-docente", HOJE)[0]
    diario = vaga | {"id": "dr-edital-1505-2026-1197639529", "titulo": "x", "fonte": "DR"}
    assert achar_repetidas([vaga, diario]) == {diario["id"]: vaga["id"]}
