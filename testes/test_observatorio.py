"""Testes das consultas que alimentam os gráficos."""

import pytest

import banco
import observatorio
from testes.test_banco import FONTE, vaga

DIA = "2027-02-10"


@pytest.fixture
def conexao():
    conexao = banco.abrir(":memory:")
    yield conexao
    conexao.close()


def resumir(conexao, *vagas, dia=DIA):
    banco.guardar(conexao, FONTE, dia, list(vagas))
    banco.classificar(conexao)
    return observatorio.montar_resumos(conexao)["trimestres"]


@pytest.mark.parametrize("dia, trimestre", [
    ("2026-12-22", ("4.º trimestre de 2026", "2026-10-01", "2026-12-31")),
    ("2027-01-01", ("1.º trimestre de 2027", "2027-01-01", "2027-03-31")),
    ("2027-06-30", ("2.º trimestre de 2027", "2027-04-01", "2027-06-30")),
    ("2028-02-29", ("1.º trimestre de 2028", "2028-01-01", "2028-03-31"))])
def test_trimestre(dia, trimestre):
    assert observatorio.trimestre_de(dia) == trimestre


@pytest.mark.parametrize("nome, tipo", [
    ("Universidade do Porto", observatorio.UNIVERSIDADES),
    ("Iscte - Instituto Universitário de Lisboa", observatorio.UNIVERSIDADES),
    # hoje chamam-se universidades, mas são os antigos politécnicos
    ("Universidade Politécnica de Bragança", observatorio.POLITECNICOS),
    ("Universidade de Leiria e Oeste", observatorio.POLITECNICOS),
    ("Instituto Politécnico de Beja", observatorio.POLITECNICOS),
    ("INESC TEC", observatorio.CENTROS),
    ("Universidade Católica Portuguesa", observatorio.PRIVADAS),
    ("Fundação Oriente", observatorio.PRIVADAS),
    ("Fundação para a Ciência e a Tecnologia", observatorio.OUTRAS),
    ("Município de Sines", observatorio.OUTRAS),
    (None, observatorio.OUTRAS)])
def test_tipo_de_instituicao(nome, tipo):
    assert observatorio.tipo_de_instituicao(nome) == tipo


def test_vaga_com_duas_areas_conta_nas_duas_mas_so_uma_vez_no_total(conexao):
    [resumo] = resumir(conexao, vaga("a", DIA, area="Sociologia ou Matemática"))
    assert resumo["vinculos"] == [{"vinculo": "bolsa", "vagas": 1}]
    assert [(linha["grupo"], linha["vagas"]) for linha in resumo["areas"]] == [
        ("Ciências exatas e naturais", 1), ("Ciências sociais", 1)]


def test_tecnicas_ficam_fora(conexao):
    tecnica = vaga("t", DIA, vinculo="outro", titulo="Técnico Superior")
    [resumo] = resumir(conexao, vaga("a", DIA), tecnica)
    assert resumo["cobertura"]["vagas"] == 1


@pytest.mark.parametrize("prazos, mediana", [
    (["2027-02-11"], 10), (["2027-02-11", "2027-02-21"], 15),
    # um prazo muito longo quase não mexe na mediana; a média seria 40
    (["2027-02-11", "2027-02-21", "2027-05-02"], 20)])
def test_mediana(conexao, prazos, mediana):
    [resumo] = resumir(conexao, *[
        vaga(str(i), DIA, data_abertura="2027-02-01", prazo=prazo)
        for i, prazo in enumerate(prazos)])
    assert resumo["dias"][0]["mediana"] == mediana


def test_vaga_sem_datas_e_contada_a_parte(conexao):
    [resumo] = resumir(conexao, vaga("a", DIA, data_abertura="", prazo=""))
    assert resumo["dias"] == []
    assert resumo["cobertura"]["sem_duracao"] == 1


def test_cada_vaga_conta_so_no_trimestre_em_que_apareceu(conexao):
    resumir(conexao, vaga("a", "2027-03-31"), dia="2027-03-31")
    novo, velho = resumir(conexao, vaga("a", "2027-04-01"), vaga("b", "2027-04-01"), dia="2027-04-01")
    assert (velho["nome"], velho["cobertura"]["vagas"]) == ("1.º trimestre de 2027", 1)
    assert (novo["nome"], novo["cobertura"]["vagas"]) == ("2.º trimestre de 2027", 1)
    # a fonte entrou no fim de março: em janeiro ainda não era acompanhada
    assert velho["cobertura"]["fontes_o_periodo_todo"] == 0
    assert novo["cobertura"]["fontes_o_periodo_todo"] == 1
