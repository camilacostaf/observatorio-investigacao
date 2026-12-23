"""Testes do que vai para o site."""

import pytest

import banco
import gerar_site
from testes.test_banco import vaga

PORTO = "Universidade do Porto (Apply)"
DIARIO = "Diário da República, 2.ª série"


@pytest.fixture
def conexao():
    conexao = banco.abrir(":memory:")
    yield conexao
    conexao.close()


def titulos(conexao, hoje):
    banco.classificar(conexao)
    return [v["titulo"] for v in gerar_site.montar_dados(conexao, hoje)["vagas"]]


def test_vencida_some_do_site_mas_fica_no_banco(conexao):
    dia = "2027-01-10"
    banco.guardar(conexao, PORTO, dia, [
        vaga("a", dia, fonte=PORTO, titulo="Termina hoje", prazo="2027-01-10"),
        vaga("b", dia, fonte=PORTO, titulo="Venceu ontem", prazo="2027-01-09")])
    assert titulos(conexao, dia) == ["Termina hoje"]
    assert banco.contar(conexao) == 2


def test_vaga_retirada_pela_universidade_some_do_site(conexao):
    banco.guardar(conexao, PORTO, "2027-01-01", [
        vaga("a", "2027-01-01", fonte=PORTO, titulo="Retirada", prazo="2027-02-01")])
    banco.guardar(conexao, PORTO, "2027-01-02", [
        vaga("b", "2027-01-02", fonte=PORTO, titulo="Continua", prazo="2027-02-01")])
    assert titulos(conexao, "2027-01-02") == ["Continua"]


def test_diario_sem_prazo_fica_30_dias(conexao):
    banco.guardar(conexao, DIARIO, "2027-01-01", [
        vaga("dr-1", "2027-01-01", fonte=DIARIO, titulo="Concurso", prazo="",
             data_abertura="2027-01-01")])
    banco.guardar(conexao, DIARIO, "2027-01-31", [], aceita_zero=True)
    assert titulos(conexao, "2027-01-31") == ["Concurso"]
    assert titulos(conexao, "2027-02-01") == []


@pytest.mark.parametrize("titulo, partes", [
    ("IT137-26-537 - Bolsas de Investigação: Matemática ou áreas afins.",
     ("IT137-26-537", "Bolsa de investigação", "Matemática ou áreas afins")),
    ("BOLS-FEUP-26-112 - Bolsa de investigação: Engenharia: Química",
     ("BOLS-FEUP-26-112", "Bolsa de investigação", "Engenharia: Química")),
    ("Concurso - dois lugares: Letras", ("", "", "Concurso - dois lugares: Letras")),
])
def test_separa_o_titulo(titulo, partes):
    assert gerar_site.separar_titulo(titulo) == partes


def test_link_que_nao_e_https_interrompe(conexao):
    dia = "2027-01-01"
    banco.guardar(conexao, PORTO, dia, [
        vaga("a", dia, fonte=PORTO, link_oficial="javascript:alert(1)")])
    with pytest.raises(ValueError, match="link estranho"):
        titulos(conexao, dia)


def test_toda_fonte_coletada_esta_na_pagina_de_fontes():
    from coletar import COLETORES
    assert {coletor.FONTE for coletor in COLETORES.values()} == set(gerar_site.FONTES)


def test_site_diz_que_fonte_nao_foi_lida_na_ultima_coleta(conexao):
    outra = "Universidade de Coimbra (Apply)"
    banco.guardar(conexao, PORTO, "2027-01-01", [vaga("a", "2027-01-01", fonte=PORTO)])
    banco.guardar(conexao, outra, "2027-01-01", [vaga("b", "2027-01-01", fonte=outra)])
    banco.guardar(conexao, PORTO, "2027-01-02", [vaga("a", "2027-01-02", fonte=PORTO)])
    banco.classificar(conexao)
    fontes = gerar_site.montar_dados(conexao)["fontes"]
    assert {f["verificada_em"]: f["lida"] for f in fontes} == {
        "2027-01-01": False, "2027-01-02": True}
