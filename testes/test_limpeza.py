"""Testes das regras de classificação, com textos reais de 22/12/2026."""

import pytest

import banco
from limpeza import (A_CONFIRMAR, AGRARIAS, ENGENHARIA, EXATAS, HUMANIDADES, SAUDE,
                     SOCIAIS, descobrir_areas, fica_de_fora)
from testes.test_banco import FONTE, vaga

DIA = "2027-01-01"


@pytest.mark.parametrize("texto, esperadas", [
    ("Engenharia Química", {ENGENHARIA}),  # não é também Química
    ("Química ou Engenharia Química", {EXATAS, ENGENHARIA}),
    ("Física, Engª Física ou Engª Biomédica", {EXATAS, ENGENHARIA}),
    ("Civil Engineering", {ENGENHARIA}),
    ("Biologia, Ciências do Solo, Engenharia Agronómica, Engenharia Florestal", {EXATAS, AGRARIAS}),
    ("Ciência de Dados de Saúde", {EXATAS, SAUDE}),
    ("Enfermagem à Pessoa com Doença Crónica", {SAUDE}),
    ("Ciências Sociais e Humanidades", {SOCIAIS, HUMANIDADES}),
    ("Antropologia Biológica", {SOCIAIS, EXATAS}),
    ("Sociologia", {SOCIAIS}),
    ("Estudos Clássicos, no Ramo de Mundo Antigo", {HUMANIDADES}),
    ("SENSOPAD - Sensing ENdometriosiS On Portable Auxiliary Devices", {A_CONFIRMAR}),
    ("", {A_CONFIRMAR}),
])
def test_areas(texto, esperadas):
    assert set(descobrir_areas(texto, "título qualquer")) == esperadas


def test_area_no_diario_da_republica_so_quando_e_anunciada():
    com_area = ("Concurso para um professor auxiliar, na área disciplinar de Estudos Alemães, "
                "da Faculdade de Medicina.")
    assert descobrir_areas(A_CONFIRMAR, com_area) == [HUMANIDADES]
    sem_area = "Procedimento concursal para um investigador da Faculdade de Medicina."
    assert descobrir_areas(A_CONFIRMAR, sem_area) == [A_CONFIRMAR]


@pytest.fixture
def conexao():
    conexao = banco.abrir(":memory:")
    yield conexao
    conexao.close()


def ids_visiveis(conexao):
    return [linha["id"] for linha in conexao.execute("SELECT id FROM observatorio ORDER BY id")]


def test_vaga_tecnica_nao_entra(conexao):
    tecnica = vaga("t", DIA, vinculo="outro", titulo="TEG-1 - Técnico superior: Compras")
    # Uma bolsa que cita um técnico continua a ser bolsa.
    bolsa = vaga("b", DIA, titulo="Bolsa de apoio técnico à investigação")
    assert banco.guardar(conexao, bolsa["fonte"], DIA, [tecnica, bolsa]) == 1
    banco.classificar(conexao)
    assert ids_visiveis(conexao) == ["b"]
    # O registro da coleta mostra tudo o que a fonte publicou.
    assert conexao.execute("SELECT vagas FROM coletas").fetchone()[0] == 2


def test_repetida_fica_guardada_mas_nao_aparece(conexao):
    comum = {"instituicao": "Universidade X", "vinculo": "contrato"}
    site = vaga("x-1", DIA, fonte="Universidade X (Apply)", titulo="IT160-26-46 - Investigador", **comum)
    igual = vaga("dr-1", DIA, fonte="DR", titulo="Concurso. Referência: IT160-26-46.", **comum)
    # 26-4 é o começo de 26-46, mas é outra vaga.
    outra = vaga("dr-2", DIA, fonte="DR", titulo="Concurso. Referência: IT160-26-4.", **comum)
    banco.guardar(conexao, site["fonte"], DIA, [site])
    banco.guardar(conexao, "DR", DIA, [igual, outra])
    banco.classificar(conexao)
    assert banco.contar(conexao) == 3
    assert ids_visiveis(conexao) == ["dr-2", "x-1"]


def test_classificar_de_novo_nao_duplica(conexao):
    banco.guardar(conexao, "Fonte de teste", DIA, [vaga("a", DIA, area="Sociologia ou Biologia")])
    banco.classificar(conexao)
    banco.classificar(conexao)
    areas = {linha["area"] for linha in conexao.execute("SELECT area FROM vaga_areas")}
    assert areas == {SOCIAIS, EXATAS}


@pytest.mark.parametrize("titulo, fora", [
    ("Abertura de concurso interno de promoção para recrutamento de um Professor Coordenador", True),
    ("Concurso interno para promoção para três postos de trabalho", True),
    ("Edital para Concurso documental interno de promoção à categoria de professor", True),
    ("Bolsas para Pagamento da Propina Anual a Estudantes do 3º Ciclo do Doutoramento", True),
    ("Concurso documental internacional para um professor auxiliar", False),
    ("Concurso para professor auxiliar convidado de Medicina Interna", False),
    ("Bolsa de Investigação em promoção da saúde", False),
    ("Bolsa de doutoramento, com pagamento de propinas", False)])
def test_promocoes_internas_e_propinas_ficam_de_fora(titulo, fora):
    assert fica_de_fora({"vinculo": "docência", "titulo": titulo}) is fora


def test_o_que_fica_de_fora_nao_entra_no_banco():
    conexao = banco.abrir(":memory:")
    banco.guardar(conexao, FONTE, "2027-01-01", [
        vaga("a", "2027-01-01"),
        vaga("b", "2027-01-01", titulo="Concurso interno de promoção a professor")])
    assert banco.contar(conexao) == 1
    conexao.close()
