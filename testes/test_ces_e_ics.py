"""Testes do CES e do ICS-ULisboa.

Em 22/12/2026 os dois diziam não ter vagas. Os testes usam versões anteriores das
páginas, guardadas pelo Internet Archive, com os nomes de pessoas trocados.
"""

from pathlib import Path

import pytest

from coletores import ces, comum, ics
from limpeza import achar_repetidas, descobrir_areas
from testes.test_banco import vaga

PAGINAS = Path(__file__).parent / "paginas"


def pagina(nome):
    return (PAGINAS / f"{nome}.html").read_text(encoding="utf-8")


def ler(coletor, nome, hoje):
    vagas = coletor.ler_lista(pagina(nome), hoje)
    for v in vagas:
        comum.validar(v)
        assert "Nome Apelido" not in str(v)  # não guardamos quem coordena
    assert len({v["id"] for v in vagas}) == len(vagas)
    return vagas


def test_ics_contratos_a_termo_do_mesmo_projeto():
    vagas = ler(ics, "ics_2026", "2026-02-02")
    assert [(v["vinculo"], v["prazo"]) for v in vagas] == [("contrato", "2026-02-02")] * 3
    assert vagas[0]["titulo"].endswith("Imagination Literacy/Literacia da Imaginação")
    assert vagas[0]["link_oficial"].endswith("/a_aviso_dr_inv_junior_imagine_lit.pdf")
    assert ler(ics, "ics_2026", "2026-02-03") == []


def test_ics_bolsas_sem_carreira_nem_manifestacoes_de_interesse():
    vagas = ler(ics, "ics_2023", "2023-10-12")
    assert [v["vinculo"] for v in vagas] == ["contrato"] + ["bolsa"] * 7
    assert not [v for v in vagas if "indeterminado" in v["titulo"]]
    # O instituto é de ciências sociais, mas esta bolsa pede biologia.
    assert vagas[-1]["titulo"].startswith("Edital n.º 16/2023")
    assert descobrir_areas(vagas[-1]["area"], "") == ["Ciências exatas e naturais"]
    assert descobrir_areas(vagas[1]["area"], "") == ["Ciências sociais"]


def test_ces_bolsas_e_contratos():
    bolsas = ler(ces, "ces_2025", "2025-09-20")
    assert [(v["id"], v["vinculo"], v["prazo"]) for v in bolsas] == [
        ("ces-528", "bolsa", "2025-09-30")]  # a outra tinha acabado na véspera
    assert bolsas[0]["titulo"].endswith("1974-75 (Ref. CES/25/2025-BI-RuralDecol)")
    contratos = ler(ces, "ces_2024", "2024-07-19")
    assert [v["vinculo"] for v in contratos] == ["contrato"] * 2
    assert descobrir_areas(contratos[0]["area"], "") == ["Ciências sociais", "Humanidades e artes"]


@pytest.mark.parametrize("coletor, nome", [(ics, "ics_vazia"), (ces, "ces_vazia")])
def test_sem_vagas_e_normal_mas_pagina_diferente_interrompe(coletor, nome, capsys):
    assert ler(coletor, nome, "2026-12-22") == []
    assert capsys.readouterr().err == ""
    with pytest.raises(ValueError, match="Verificar o site"):
        coletor.ler_lista("<p>Novo portal</p>", "2026-12-22")


def test_ics_avisa_se_nao_consegue_ler(capsys):
    html = pagina("ics_2026")
    assert ics.ler_lista(html.replace("O prazo de candidaturas", "O fim"), "2026-01-28") == []
    assert "sem prazo legível" in capsys.readouterr().err
    vazia = pagina("ics_vazia").replace("Neste momento não há processos a decorrer", "Ver anexo")
    assert ics.ler_lista(vazia, "2026-12-22") == []
    assert "secção sem vagas legíveis" in capsys.readouterr().err


def test_contrato_do_ics_no_diario_nao_conta_duas_vezes():
    def ato(id, dia, titulo="Recrutamento de investigador, nível inicial, a termo"):
        return vaga(f"dr-{id}", dia, vinculo="contrato", titulo=titulo,
                    instituicao="Universidade de Lisboa", unidade="Instituto de Ciências Sociais")

    contratos = [vaga(f"ics-{i}", "2027-01-14", vinculo="contrato", fonte="ICS-ULisboa")
                 for i in "ab"]
    atos = [ato(1, "2027-01-12"), ato(2, "2027-01-12"), ato(3, "2027-01-12"),
            ato(4, "2027-03-12"), ato(5, "2027-01-12", "Recrutamento de investigador auxiliar")]
    # Dois contratos no site só podem explicar dois atos; o de março e o de carreira são outros.
    assert achar_repetidas(contratos + atos) == {"dr-1": "ics-a", "dr-2": "ics-b"}
