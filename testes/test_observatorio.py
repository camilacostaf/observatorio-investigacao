"""Testes das consultas que alimentam os gráficos."""

from datetime import date, timedelta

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


def test_grau_por_vinculo(conexao):
    [resumo] = resumir(conexao, vaga("a", DIA, titulo="Bolsa para Licenciado"), vaga("b", DIA),
                       vaga("c", DIA, vinculo="contrato", titulo="Investigador Doutorado"))
    linhas = [(linha["grupo"], linha["vinculo"], linha["vagas"]) for linha in resumo["graus"]]
    assert sorted(linhas) == [("doutoramento", "contrato", 1), ("licenciatura", "bolsa", 1),
                              ("não informado", "bolsa", 1)]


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
    # a fonte entrou no fim de março: "a" já estava aberta, "b" é mesmo nova
    assert velho["cobertura"]["ja_abertas"] == 1
    assert novo["cobertura"]["ja_abertas"] == 0


def acompanhar(conexao, fonte, de, ate, aparecem=(), a_cada=1):
    """Simula coletas de "de" até "ate". aparecem: {dia: [vagas]}."""
    dia, fim = date.fromisoformat(de), date.fromisoformat(ate)
    aparecem = dict(aparecem)
    while dia <= fim:
        texto = dia.isoformat()
        banco.guardar(conexao, fonte, texto, aparecem.get(texto, []), aceita_zero=True)
        dia += timedelta(days=a_cada)


def comparar(conexao):
    banco.classificar(conexao)
    segundo = observatorio.montar_resumos(conexao)["trimestres"][0]
    assert segundo["nome"] == "2.º trimestre de 2027"
    return segundo["comparacao"]


def novas(fonte, *dias, **mudancas):
    return {dia: [vaga(f"{fonte}-{dia}", dia, fonte=fonte, **mudancas)] for dia in dias}


ANTIGA = novas("antiga", "2026-12-22", "2027-01-05", "2027-04-05", "2027-05-05")


def test_comparacao_ignora_as_vagas_que_ja_estavam_abertas(conexao):
    acompanhar(conexao, "antiga", "2026-12-22", "2027-06-30", ANTIGA)
    assert comparar(conexao) == {
        "anterior": "1.º trimestre de 2027", "fontes": 1,
        "vinculos": [{"vinculo": "bolsa", "antes": 1, "depois": 2}]}


def test_fonte_nova_nao_e_aumento(conexao):
    acompanhar(conexao, "antiga", "2026-12-22", "2027-06-30", ANTIGA)
    acompanhar(conexao, "nova", "2027-04-10", "2027-06-30",
               novas("nova", "2027-04-10", "2027-04-11", "2027-04-12"))
    assert comparar(conexao)["vinculos"] == [{"vinculo": "bolsa", "antes": 1, "depois": 2}]


def test_fonte_que_falhou_muitos_dias_nao_e_queda(conexao):
    acompanhar(conexao, "antiga", "2026-12-22", "2027-06-30", ANTIGA)
    acompanhar(conexao, "falhou", "2026-12-22", "2027-04-20", novas("falhou", "2027-01-08"))
    acompanhar(conexao, "falhou", "2027-04-29", "2027-06-30")  # 9 dias depois
    acompanhar(conexao, "parou", "2026-12-22", "2027-06-20", novas("parou", "2027-01-08"))
    # falhas curtas não excluem: as vagas ficam abertas mais tempo do que isso
    acompanhar(conexao, "semanal", "2026-12-25", "2027-06-25", novas("semanal", "2027-01-08"), a_cada=7)
    assert comparar(conexao)["fontes"] == 2
    assert comparar(conexao)["vinculos"] == [{"vinculo": "bolsa", "antes": 2, "depois": 2}]


def test_trimestre_a_meio_nao_se_compara(conexao):
    acompanhar(conexao, "antiga", "2026-12-22", "2027-06-29", ANTIGA)
    assert comparar(conexao) is None


def test_site_novo_nao_esconde_a_vaga_que_o_diario_ja_mostrava(conexao):
    diario = "Diário da República, 2.ª série"
    ato = vaga("dr-edital-1220-2027-1", "2027-05-03", fonte=diario, titulo="Edital IT160-27-46",
               instituicao="Universidade de Coimbra")
    site = vaga("uc-1", "2027-05-03", fonte="Universidade de Coimbra (Apply)",
                titulo="IT160-27-46 - Bolsa", instituicao="Universidade de Coimbra")
    acompanhar(conexao, diario, "2026-12-22", "2027-06-30", {"2027-05-03": [ato]})
    acompanhar(conexao, site["fonte"], "2027-05-03", "2027-06-30", {"2027-05-03": [site]})
    assert comparar(conexao)["vinculos"] == [{"vinculo": "bolsa", "antes": 0, "depois": 1}]
    assert conexao.execute("SELECT COUNT(*) FROM observatorio").fetchone()[0] == 1
