"""Docentes de Évora e da NOVA FCSH, e investigadores de Évora (páginas de 22/12/2026)."""

from pathlib import Path

import httpx
import pytest

from coletores import comum, editais, leiria, uevora_docentes, uevora_investigadores
from coletores.apply import NOVA_FCSH, Apply
from coletores.diario_republica import converter
from limpeza import achar_repetidas, descobrir_areas
from testes.test_politecnica_beja import criar_pdf

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"
EDITAL = [
    "1/4 Edital n.º 1539/2026 03-12-2026 N.º 234 2.ª série UNIVERSIDADE DE ÉVORA",
    "Sumário: Concurso documental internacional para recrutamento de um professor auxiliar",
    "para a área disciplinar de História da Arte, da Escola de Ciências Sociais.",
    "Torna-se público que pelo prazo de 30 dias úteis, a contar do dia imediato ao da",
    "publicação do presente Edital no Diário da República, está aberto concurso"]


def ler(nome):
    return (PAGINAS / nome).read_text(encoding="utf-8")


@pytest.mark.parametrize("publicacao, prazo", [
    # Prazos verdadeiros da NOVA FCSH, que publica a data final: servem de prova da conta.
    ("2026-08-13", "2026-09-24"), ("2026-10-30", "2026-12-15"), ("2026-11-05", "2026-12-21"),
    ("2026-12-03", "2027-01-19")])
def test_trinta_dias_uteis(publicacao, prazo):
    assert editais.somar_dias_uteis(publicacao, 30) == prazo


def test_feriados_que_mudam_de_dia():
    assert [editais.domingo_de_pascoa(ano).isoformat() for ano in (2024, 2025, 2026, 2027)] == [
        "2024-03-31", "2025-04-20", "2026-04-05", "2027-03-28"]
    # Quinta 25/03/2027 e Sexta-feira Santa: o dia útil seguinte é segunda.
    assert editais.somar_dias_uteis("2027-03-25", 1) == "2027-03-29"


def coletar_docentes(edital, hoje=HOJE):
    pedidos = []

    def responder(pedido):
        pedidos.append(str(pedido.url))
        if "gdoc" in pedido.url.host:
            return httpx.Response(200, content=criar_pdf(edital))
        nome = {"427": "uevora_docentes.html", "11140": "uevora_docentes_2026.html"}.get(
            pedido.url.params["folder"], "uevora_docentes_concurso.html")
        # A pasta de 2025 também é pedida, mas aqui fica sem concursos.
        return httpx.Response(200, text="" if pedido.url.params["folder"] == "10371" else ler(nome))

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    return uevora_docentes.coletar(hoje, cliente, pausa=0), pedidos


def test_evora_docentes_da_arvore_ate_a_vaga():
    vagas, pedidos = coletar_docentes(EDITAL)
    vaga = vagas[0]
    comum.validar(vaga)
    assert (vaga["id"], vaga["data_abertura"], vaga["prazo"], vaga["unidade"], vaga["area"]) == (
        "uevora-edital-1539-2026", "2026-12-03", "2027-01-19", "Escola de Ciências Sociais",
        "História da Arte")
    assert descobrir_areas(vaga["area"], vaga["titulo"]) == ["Humanidades e artes"]
    # Só as oito pastas mais novas, e só o edital: nunca os papéis do júri.
    assert "folder=11635" in pedidos[3] and "folder=11620" in pedidos[5]
    assert {p for p in pedidos if "gdoc" in p} == {"https://gdoc.uevora.pt/1047644"}
    assert len(pedidos) == 3 + 8 * 2


def test_evora_a_escola_nao_fica_na_area():
    edital = [linha.replace("História da Arte, da Escola", "Enfermagem da Escola")
              for linha in EDITAL]
    assert coletar_docentes(edital)[0][0]["area"] == "Enfermagem"


def test_evora_docentes_vencido_e_antigo():
    assert coletar_docentes(EDITAL, "2027-01-20")[0] == []
    vagas, pedidos = coletar_docentes(EDITAL, "2027-03-20")
    assert vagas == [] and not [p for p in pedidos if "gdoc" in p]  # nem abre o PDF


def test_evora_edital_ilegivel_avisa(capsys):
    assert coletar_docentes(["digitalizado"])[0] == []
    assert "sem prazo legível" in capsys.readouterr().err


def test_evora_arvore_diferente_interrompe():
    cliente = httpx.Client(transport=httpx.MockTransport(
        lambda p: httpx.Response(200, text="<html>Em manutenção</html>")))
    with pytest.raises(ValueError):
        uevora_docentes.coletar(HOJE, cliente, pausa=0)


def test_evora_o_edital_do_diario_e_a_mesma_vaga():
    vaga = coletar_docentes(EDITAL)[0][0]
    ato = converter("Universidade de Évora Concurso para professor auxiliar",
                    "https://diariodarepublica.pt/dr/detalhe/edital/1539-2026-1207",
                    "2026-12-03", HOJE)
    ato["id"] = "dr-edital-1539-2026-1207"
    assert achar_repetidas([vaga, ato]) == {ato["id"]: vaga["id"]}


def test_evora_investigadores(capsys):
    html = ler("uevora_rh.html")
    assert uevora_investigadores.ler_lista(html, HOJE) == []  # só chefias nesse dia
    titulo = "Procedimento concursal para o cargo de Coordenador Gabinete Júridico"
    assert titulo in html
    [vaga] = uevora_investigadores.ler_lista(
        html.replace(titulo, "Investigador Auxiliar em História"), HOJE)
    comum.validar(vaga)
    assert (vaga["vinculo"], vaga["cidade"]) == ("contrato", "Évora")
    assert uevora_investigadores.ler_lista(html.replace(titulo, "Professor Auxiliar"), HOJE) == []
    assert "há um docente" in capsys.readouterr().err


def test_le_as_paginas_seguintes():
    pedidos = []

    def responder(pedido):
        pedidos.append(str(pedido.url))
        return httpx.Response(200, text='<a href="/x?recruitment_processes_list_3_page=2">2</a>'
                                        '<a href="/x?recruitment_processes_list_3_page=3">3</a>')

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    assert len(leiria.baixar_paginas(cliente, "https://x.pt/x", 0)) == 3
    assert pedidos[2] == "https://x.pt/x?recruitment_processes_list_3_page=3"


def test_nova_fcsh_docentes(monkeypatch):
    assert NOVA_FCSH.FONTE == "NOVA FCSH (Apply)"
    monkeypatch.setattr(Apply, "percorrer_paginas", lambda *_: ([], 0))
    assert NOVA_FCSH.coletar(HOJE, httpx.Client(), pausa=0) == []
    # O Diário escreve "Nova": sem o nome padronizado, o mesmo concurso contaria duas vezes.
    ato = converter("Universidade Nova de Lisboa - Faculdade de Ciências Sociais e Humanas "
                    "Concurso para professor auxiliar, DOCAUX-NOVAFCSH-26-14", "https://x/1/2",
                    HOJE, HOJE)
    vaga = {"id": "fcsh-rh-1", "fonte": NOVA_FCSH.FONTE, "instituicao": NOVA_FCSH.instituicao,
            "titulo": "DOCAUX-NOVAFCSH-26-14 - Professor Auxiliar: Sociologia",
            "vinculo": "docência"}
    assert achar_repetidas([vaga, ato]) == {ato["id"]: "fcsh-rh-1"}
