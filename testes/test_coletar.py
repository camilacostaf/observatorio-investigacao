"""Testes do comando que junta coletores e banco, com coletores de mentira."""

from contextlib import closing
from types import SimpleNamespace

import threading

import httpx

import banco
import coletar
from coletores import comum
from testes.test_banco import FONTE, vaga


def test_uma_fonte_com_erro_nao_para_as_outras(tmp_path, capsys):
    def quebrar(hoje):
        raise RuntimeError("site fora do ar")

    fontes = {
        "ruim": SimpleNamespace(FONTE="Ruim", coletar=quebrar),
        "boa": SimpleNamespace(FONTE=FONTE, coletar=lambda hoje: [vaga("a", hoje)]),
    }
    assert coletar.executar(fontes, "2027-01-01", tmp_path, espera=0) == ["ruim"]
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
        assert coletar.executar(fontes, dia, tmp_path, espera=0) == []
    assert visitas == ["2027-01-01", "2027-01-02"]


def test_zero_vagas_so_e_aceito_onde_e_normal(tmp_path):
    fontes = {
        "normal": SimpleNamespace(FONTE="A", ACEITA_ZERO=True, coletar=lambda hoje: []),
        "estranho": SimpleNamespace(FONTE="B", coletar=lambda hoje: []),
    }
    assert coletar.executar(fontes, "2027-01-01", tmp_path, espera=0) == ["estranho"]


def test_segunda_tentativa_so_para_quem_falhou(tmp_path):
    visitas = {"instavel": 0, "boa": 0}

    def visitar(nome):
        def coletar_fonte(hoje):
            visitas[nome] += 1
            if nome == "instavel" and visitas[nome] == 1:
                raise TimeoutError("demorou a responder")
            return [vaga(nome, hoje)]
        return coletar_fonte

    fontes = {nome: SimpleNamespace(FONTE=FONTE, coletar=visitar(nome)) for nome in visitas}
    assert coletar.executar(fontes, "2027-01-01", tmp_path, espera=0) == []
    assert visitas == {"instavel": 2, "boa": 1}


def test_correcao_no_arquivo_bruto_chega_ao_banco(tmp_path, capsys):
    # A vaga só apareceu num dia, como acontece no Diário da República.
    dias = {"2027-01-01": [vaga("a", "2027-01-01", prazo="")],
            "2027-01-02": [vaga("b", "2027-01-02")]}
    fontes = {"boa": SimpleNamespace(FONTE=FONTE, coletar=lambda hoje: dias[hoje])}
    coletar.executar(fontes, "2027-01-01", tmp_path, espera=0)
    bruto = tmp_path / "brutos" / "boa-2027-01-01.csv"
    comum.gravar_csv([vaga("a", "2027-01-01", prazo="2027-02-01")], bruto)
    assert coletar.executar(fontes, "2027-01-02", tmp_path, espera=0) == []
    with closing(banco.abrir(tmp_path / "observatorio.db")) as conexao:
        assert conexao.execute("SELECT prazo FROM vagas WHERE id = 'a'").fetchone()[0] == "2027-02-01"
        assert banco.contar(conexao) == 2
    # Um arquivo antigo estragado avisa, e a coleta do dia continua.
    comum.gravar_csv([vaga("a", "2027-01-01", prazo="amanhã")], bruto)
    assert coletar.executar(fontes, "2027-01-02", tmp_path, espera=0) == []
    assert "boa-2027-01-01.csv não foi recarregado" in capsys.readouterr().err


def test_fontes_diferentes_sao_visitadas_ao_mesmo_tempo(tmp_path):
    encontro = threading.Barrier(2, timeout=5)  # só abre se as duas chegarem juntas

    def visitar(hoje):
        encontro.wait()
        return [vaga(threading.current_thread().name, hoje)]

    fontes = {nome: SimpleNamespace(FONTE=FONTE, coletar=visitar) for nome in ("a", "b")}
    assert coletar.executar(fontes, "2027-01-01", tmp_path, espera=0) == []


def test_pausa_entre_pedidos_ao_mesmo_site():
    esperas = []
    rodizio = comum.Rodizio(pausa=2, relogio=lambda: 100, dormir=esperas.append)
    for endereco in ("https://a.pt/1", "https://b.pt/1", "https://a.pt/2", "https://a.pt/3"):
        rodizio.esperar(httpx.Request("GET", endereco))
    # b.pt não espera por a.pt; em a.pt, cada pedido espera a sua vez
    assert esperas == [2, 4]


def test_o_cliente_comum_usa_o_rodizio():
    with comum.criar_cliente() as cliente:
        assert comum.RODIZIO.esperar in cliente.event_hooks["request"]
