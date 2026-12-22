"""Bolsas da ESE e da ESS do Porto, e a leitura de editais, com páginas de 22/12/2026."""

from pathlib import Path

import httpx
import pytest

from coletores import comum, editais
from coletores import politecnica_porto as porto
from limpeza import descobrir_areas
from testes.test_politecnica_beja import criar_pdf

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"


def ler(nome):
    return (PAGINAS / nome).read_text(encoding="utf-8")


@pytest.mark.parametrize("frase, periodo", [
    # As frases são dos editais verdadeiros, com os espaços que o PDF devolve.
    ("aberto no período de 10 dias úteis, de 20 / 1 1 /202 6 a 04 / 1 2 /202 6 . Data",
     ("2026-11-20", "2026-12-04")),
    ("aberto no período de 10 dias úteis, de 23/ 12/ 2026 a 12/ 01/ 2027. Data",
     ("2026-12-23", "2027-01-12")),
    ("aberto no período de 21 de setembro a 02 de outubro de 2026. As",
     ("2026-09-21", "2026-10-02")),
    ("aberto no período entre 3 e 14 de novembro de 2025. As", ("2025-11-03", "2025-11-14")),
    ("aberto no período de 20 de dezembro a 5 de janeiro de 2027.", ("2026-12-20", "2027-01-05")),
    ("aberto no período de 1 de dezembro de 2026 a 30 de dezembro de 2026, prazo",
     ("2026-12-01", "2026-12-30")),
    ("As candidaturas decorrem em breve.", None)])
def test_achar_periodo(frase, periodo):
    assert editais.achar_periodo(frase) == periodo


def test_achar_area():
    texto = "condições: 1. ÁREA CIENTÍFICA Ciências da Saúde e do Ambiente. 2. REQUISITOS DE ADMISSÃO"
    assert editais.achar_area(texto) == "Ciências da Saúde e do Ambiente"
    assert editais.achar_area("nada") == "a confirmar"


def test_ess_le_as_oito_mais_novas():
    bolsas = porto.ler_lista_da_ess(ler("ess.html"))
    assert [b["codigo"] for b in bolsas[:3]] == ["bi-2026-29", "bi-2026-28", "bi-2026-27"]
    assert len(bolsas) == 8
    assert bolsas[2]["titulo"] == "Bolsa de Investigação (Ref. E2S/RETAILL/00386800/BI/2026/27)"
    assert bolsas[2]["edital"].endswith("ESS_RETAILL_00386800_BI_2026_27_PT.pdf")


def test_ese_so_os_concursos_abertos():
    assert [b["titulo"] for b in porto.ler_lista_da_ese(ler("ese.html"))] == [
        "Bolsas de Investigação no âmbito da Unidade CIPEM/INET",
        "Bolsa de Investigação Pós-Doutoral Ciências da Educação / Psicologia"]


def coletar(escola, frases, hoje):
    def responder(pedido):
        endereco = str(pedido.url)
        if endereco.endswith(".pdf"):
            return httpx.Response(200, content=criar_pdf(frases))
        if endereco.endswith("/bolsas-de-investigacao"):
            return httpx.Response(200, text=ler(f"{escola.sigla}.html"))
        return httpx.Response(200, text='<a href="regras.pdf">Regulamento</a>'
                                        '<a href="x/Edital_signed.pdf">Edital FE/BI/01</a>')

    return escola.coletar(hoje, httpx.Client(transport=httpx.MockTransport(responder)), pausa=0)


@pytest.mark.parametrize("escola, quantas", [(porto.ESE, 2), (porto.ESS, 8)])
def test_da_lista_ate_a_vaga(escola, quantas):
    frases = ["1. ÁREA CIENTÍFICA Ciências da Educação 2. REQUISITOS DE ADMISSÃO",
              "aberto no período de 21 de setembro a 02 de outubro de 2026."]
    vagas = coletar(escola, frases, "2026-10-02")
    assert len(vagas) == len({v["id"] for v in vagas}) == quantas
    for vaga in vagas:
        comum.validar(vaga)
    assert descobrir_areas(vagas[0]["area"], "") == ["Ciências sociais"]
    # A ESE deixa em "abertos" bolsas que já fecharam: quem decide é o edital.
    assert coletar(escola, frases, "2026-10-03") == []


def test_edital_sem_prazo_avisa(capsys):
    assert coletar(porto.ESE, ["Edital digitalizado"], HOJE) == []
    assert capsys.readouterr().err.count("sem prazo legível") == 2


@pytest.mark.parametrize("ler_lista", [porto.ler_lista_da_ese, porto.ler_lista_da_ess])
def test_pagina_diferente_interrompe(ler_lista):
    with pytest.raises(ValueError):
        ler_lista("<html><body>Em manutenção</body></html>")


def test_prorrogacao_mantem_o_id():
    antes = coletar(porto.ESS, ["aberto no período de 1/12/2026 a 23/12/2026."], HOJE)
    depois = coletar(porto.ESS, ["aberto no período de 1/12/2026 a 08/01/2027."], HOJE)
    assert [v["id"] for v in antes] == [v["id"] for v in depois]
    assert depois[0]["prazo"] == "2027-01-08"
