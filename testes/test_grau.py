"""Grau mínimo exigido (títulos e frases verdadeiros de 22/12/2026)."""

import pytest

import banco
from coletores.comum import CAMPOS
from coletores.editais import achar_grau
from coletores.inesc_tec import achar_grau as achar_grau_inesc_tec
from limpeza import descobrir_grau


@pytest.mark.parametrize("titulo, grau", [
    ("Bolsa de Investigação para Licenciado/a (Ref. PR_MUN_ODIVELAS_BI_Lic_2026)", "licenciatura"),
    ("Bolsa de Investigação para estudante Licenciado/a inscrito/a em mestrado", "licenciatura"),
    ("Bolsa de Investigação (BSc), projeto REMO", "licenciatura"),
    ("one research fellowship – ref.ª BIL/CHITMOD-CBMA/2026", "licenciatura"),
    ("Bolsa de Investigação para Licenciado ou Mestre", "licenciatura"),
    ("Bolsa de Investigação (MSc), projeto MAST", "mestrado"),
    ("Bolsa de investigação para estudante de doutoramento ou mestre inscrito", "mestrado"),
    ("IT137-26-520 - Bolsas de Investigação: Mestres na área científica de Psicologia", "mestrado"),
    ("Bolsa de Investigação Pós-Doutoral (BIPD), projeto VitalGrape", "doutoramento"),
    ("Contratado Doutorado, Sistemas de Energia (Ref. AE2026-0380)", "doutoramento"),
    ("INVTERM-FCUP-26-25 - Doutorado de nível inicial: Química", "doutoramento"),
    ("IT074-26-4 - Auxiliar: Civil Engineering", "doutoramento"),
    ("Professor/a Catedrático na área disciplinar de Sistemas", "doutoramento"),
    ("recrutamento de dois Professores Auxiliares, na área", "doutoramento"),
    ("Professor Coordenador Principal para o Departamento de Matemática", "doutoramento"),
    ("Recrutamento de um investigador-coordenador", "doutoramento"),
    # Para quem ainda estuda, sem dizer o grau que já tem.
    ("Contrato de investigador doutorando", "estudante"),
    ("Bolsa de Investigação (BI) para Estudante de Doutoramento", "estudante"),
    ("Bolsa de Investigação para Estudante de Mestrado: Sistemas", "estudante"),
    ("Bolsa de Investigação (BI) para doutorando, IEM", "estudante"),
    ("Bolsa de Iniciação a Investigação – Edital nº41/2026/BII/Inf./IEETA", "estudante"),
    ("Bolsa de Investigação UPL/2026/IDI&CA_MOPA/BII/3M", "estudante"),
    ("Bolsa de doutoramento, projeto Photosynthetic (Ref. Fellow_BID/HEU/i3S/1)", "estudante"),
    ("Bolsa de Investigação para Doutoramento em Engenharia Mecânica", "estudante"),
    # Aqui o título não chega para saber.
    ("Lugar de Professor Adjunto para a área de Gestão", "desconhecido"),
    ("DOCPUB-ESEP-26-8 - Professor Coordenador: Enfermagem", "desconhecido"),
    ("Professor Auxiliar Convidado em Gestão", "desconhecido"),
    ("INVTERM-FEUP-26-30 - Assistente de investigação: Química", "desconhecido"),
    ("SENSOPAD - Sensing On Portable Auxiliary Devices", "desconhecido")])
def test_grau_no_titulo(titulo, grau):
    assert descobrir_grau("desconhecido", titulo) == grau


def test_o_anuncio_vale_mais_do_que_o_titulo():
    assert descobrir_grau("mestrado", "Bolsa para Licenciado") == "mestrado"
    assert descobrir_grau("licenciatura", "Bolsa de Iniciação à Investigação") == "licenciatura"


@pytest.mark.parametrize("texto, grau", [
    ("1 .º - Ser titular do grau de mestre em Engenharia Informática", "mestrado"),
    ("Ser detentor de grau de licenciatura ou de mestrado, inscrito", "licenciatura"),
    ("BOLSA DE INVESTIGAÇÃO (BI LICENCIADO) RESEARCH FELLOWSHIP", "licenciatura"),
    ("Destinatários: Mestres em Engenharia de Materiais ou áreas afins, que sejam estudantes "
     "de doutoramento; ou Licenciados em Engenharia", "licenciatura"),
    ("Destinatários: Mestres em Eng. Informática, inscritos em doutoramento", "mestrado"),
    ("2 .º - Experiência em laboratório * 4 .º - Mestrado em Agronomia ou Biologia", "mestrado"),
    ("1 .º - Licenciatura em Engenharia do Ambiente * 2 .º - Dissertação de Mestrado",
     "licenciatura"),
    ("inscritos em mestrado ou licenciatura", "desconhecido"),
    ("O candidato deve estar inscrito num curso de Mestrado", "desconhecido")])
def test_grau_no_anuncio(texto, grau):
    assert achar_grau(texto) == grau


def test_inesc_tec_fica_com_o_mais_baixo():
    assert achar_grau_inesc_tec("Habilitações Académicas Mestrado Licenciatura Perfil Mínimo - "
                                "Média de licenciatura superior a 12") == "licenciatura"
    assert achar_grau_inesc_tec("Habilitações Académicas Mestrado Perfil Mínimo") == "mestrado"
    assert achar_grau_inesc_tec("Perfil Mínimo Mestrado") == "desconhecido"


def test_banco_guarda_o_grau_e_nao_o_perde():
    base = dict.fromkeys(CAMPOS, "") | {
        "id": "a", "titulo": "Bolsa", "vinculo": "bolsa", "area": "Sociologia",
        "prazo": "2027-01-10", "link_oficial": "https://exemplo.pt", "fonte": "Teste"}
    conexao = banco.abrir(":memory:")
    for dia, grau in (("2027-01-01", "mestrado"), ("2027-01-02", "desconhecido")):
        banco.guardar(conexao, "Teste", dia, [
            base | {"grau_exigido": grau, "primeira_vez_visto": dia, "ultima_vez_visto": dia}])
    banco.classificar(conexao)
    guardado = conexao.execute("SELECT grau FROM vaga_graus").fetchone()[0]
    conexao.close()
    assert guardado == "mestrado"
