"""Testes do histórico: cada teste usa um banco novo, só na memória."""

import sqlite3

import pytest

import banco
from coletores.comum import CAMPOS

FONTE = "Fonte de teste"


def vaga(id, dia, **mudancas):
    base = dict.fromkeys(CAMPOS, "") | {
        "id": id, "titulo": "Bolsa", "vinculo": "bolsa", "area": "Sociologia",
        "grau_exigido": "desconhecido", "prazo": "2027-01-10",
        "link_oficial": "https://exemplo.pt", "fonte": FONTE,
        "primeira_vez_visto": dia, "ultima_vez_visto": dia,
    }
    return base | mudancas


@pytest.fixture
def conexao():
    conexao = banco.abrir(":memory:")
    yield conexao
    conexao.close()


def buscar(conexao, id):
    return conexao.execute("SELECT * FROM vagas WHERE id = ?", (id,)).fetchone()


def test_vaga_que_saiu_do_site_continua_no_banco(conexao):
    banco.guardar(conexao, FONTE, "2027-01-01", [vaga("a", "2027-01-01"), vaga("b", "2027-01-01")])
    novas = banco.guardar(conexao, FONTE, "2027-01-02", [vaga("a", "2027-01-02"), vaga("c", "2027-01-02")])
    assert novas == 1
    assert banco.contar(conexao) == 3
    assert buscar(conexao, "a")["primeira_vez_visto"] == "2027-01-01"
    assert buscar(conexao, "a")["ultima_vez_visto"] == "2027-01-02"
    assert buscar(conexao, "b")["ultima_vez_visto"] == "2027-01-01"


def test_repetir_a_coleta_do_dia_nao_duplica(conexao):
    for _ in range(2):
        banco.guardar(conexao, FONTE, "2027-01-01", [vaga("a", "2027-01-01")])
    assert banco.contar(conexao) == 1
    assert conexao.execute("SELECT COUNT(*) FROM coletas").fetchone()[0] == 1


def test_prazo_prorrogado_atualiza_e_prazo_vazio_nao_apaga(conexao):
    banco.guardar(conexao, FONTE, "2027-01-01", [vaga("a", "2027-01-01")])
    banco.guardar(conexao, FONTE, "2027-01-02", [vaga("a", "2027-01-02", prazo="2027-02-01")])
    banco.guardar(conexao, FONTE, "2027-01-03", [vaga("a", "2027-01-03", prazo="")])
    assert buscar(conexao, "a")["prazo"] == "2027-02-01"


def test_arquivo_antigo_nao_desfaz_o_recente(conexao):
    banco.guardar(conexao, FONTE, "2027-01-02", [vaga("a", "2027-01-02", titulo="Novo")])
    banco.guardar(conexao, FONTE, "2027-01-01", [vaga("a", "2027-01-01", titulo="Antigo")])
    assert buscar(conexao, "a")["titulo"] == "Novo"


def test_banco_recusa_apagar(conexao):
    banco.guardar(conexao, FONTE, "2027-01-01", [vaga("a", "2027-01-01")])
    with pytest.raises(sqlite3.IntegrityError, match="nunca é apagada"):
        conexao.execute("DELETE FROM vagas")
    assert banco.contar(conexao) == 1


def test_data_de_entrada_da_fonte_nao_muda(conexao):
    for dia in ("2027-01-01", "2027-01-02"):
        banco.guardar(conexao, FONTE, dia, [vaga("a", dia)])
    assert conexao.execute("SELECT entrou_em FROM fontes").fetchone()[0] == "2027-01-01"


@pytest.mark.parametrize("erro", [
    {"vinculo": "estágio"}, {"prazo": "10/01/2027"}, {"link_oficial": ""}])
def test_vaga_fora_do_formato_nao_entra(conexao, erro):
    with pytest.raises(ValueError):
        banco.guardar(conexao, FONTE, "2027-01-01",
                      [vaga("a", "2027-01-01"), vaga("b", "2027-01-01", **erro)])
    assert banco.contar(conexao) == 0
