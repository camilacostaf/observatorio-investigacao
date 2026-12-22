"""Testes do comando que junta coletores e banco, com coletores de mentira."""

from types import SimpleNamespace

import coletar
from testes.test_banco import FONTE, vaga


def test_uma_fonte_com_erro_nao_para_as_outras(tmp_path, capsys):
    def quebrar(hoje):
        raise RuntimeError("site fora do ar")

    fontes = {
        "ruim": SimpleNamespace(FONTE="Ruim", coletar=quebrar),
        "boa": SimpleNamespace(FONTE=FONTE, coletar=lambda hoje: [vaga("a", hoje)]),
    }
    assert coletar.executar(fontes, "2027-01-01", tmp_path) == ["ruim"]
    saida = capsys.readouterr()
    assert "site fora do ar" in saida.err
    assert "boa: 1 vagas lidas, 1 novas" in saida.out


def test_visita_o_site_so_uma_vez_por_dia(tmp_path):
    visitas = []

    def visitar(hoje):
        visitas.append(hoje)
        return [vaga("a", hoje)]

    fontes = {"boa": SimpleNamespace(FONTE=FONTE, coletar=visitar)}
    for dia in ("2027-01-01", "2027-01-01", "2027-01-02"):
        assert coletar.executar(fontes, dia, tmp_path) == []
    assert visitas == ["2027-01-01", "2027-01-02"]


def test_zero_vagas_so_e_aceito_onde_e_normal(tmp_path):
    fontes = {
        "normal": SimpleNamespace(FONTE="A", ACEITA_ZERO=True, coletar=lambda hoje: []),
        "estranho": SimpleNamespace(FONTE="B", coletar=lambda hoje: []),
    }
    assert coletar.executar(fontes, "2027-01-01", tmp_path) == ["estranho"]
