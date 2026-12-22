"""Testes da Lusófona, do IEP da Católica e das fundações (22/12/2026)."""

import copy
import json
from pathlib import Path

import httpx
import pytest

from coletores import catolica_iep, comum, fundacoes, lusofona
from limpeza import descobrir_areas

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"


def ler(nome):
    return (PAGINAS / nome).read_text(encoding="utf-8")


LUSOFONA = json.loads(ler("lusofona.json"))


def anuncio(titulo, tipo):
    """Resposta com um só anúncio, no formato verdadeiro, mas com outro título."""
    resposta = copy.deepcopy(LUSOFONA)
    primeiro = resposta["data"]["ads"][0]
    primeiro |= {"ad_title": titulo, "ad_intro": "", "type": {"ad_type_id": tipo}}
    resposta["data"]["ads"] = [primeiro]
    return resposta


def test_lusofona_sem_concursos_internos_nem_administrativos():
    # Em 22/12 havia 7 anúncios: 2 promoções internas, 4 administrativos e 1 estágio.
    assert len(LUSOFONA["data"]["ads"]) == 7
    assert lusofona.ler_resposta(LUSOFONA, HOJE) == ([], 1)


@pytest.mark.parametrize("titulo, tipo, vinculo", [
    ("Bolsa de Investigação no projeto X", 11, "bolsa"),
    ("Aluno de Doutoramento no projeto X", 7, "bolsa"),
    ("Professor Auxiliar na área disciplinar de Sociologia", 5, "docência"),
    ("Investigador Júnior", 5, "contrato")])
def test_lusofona_vinculos(titulo, tipo, vinculo):
    [vaga], _ = lusofona.ler_resposta(anuncio(titulo, tipo), HOJE)
    comum.validar(vaga)
    assert vaga["vinculo"] == vinculo
    assert vaga["titulo"] == f"{titulo} (Ref. 20261217/001)"
    assert vaga["link_oficial"] == "https://www.ulusofona.pt/vagas/20261217-001"
    assert (vaga["cidade"], vaga["prazo"]) == ("Lisboa", "2027-02-10")


def test_lusofona_area():
    [vaga], _ = lusofona.ler_resposta(anuncio(
        "Professor Auxiliar na área disciplinar de Engenharia e Gestão Industrial da FE da "
        "Universidade Lusófona", 5), HOJE)
    assert vaga["area"] == "Engenharia e Gestão Industrial"


def test_lusofona_le_todas_as_paginas():
    pedidas = []

    def responder(pedido):
        pedidas.append(pedido.url.params["page"])
        resposta = anuncio("Investigador Júnior", 5)
        resposta["data"]["pages"] = 2
        resposta["data"]["ads"][0]["ad_ref"] = f"2026/{pedidas[-1]}"
        return httpx.Response(200, json=resposta)

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    vagas = lusofona.coletar(hoje=HOJE, cliente=cliente, pausa=0)
    assert pedidas == ["1", "2"]
    assert [v["id"] for v in vagas] == ["lusofona-2026-1", "lusofona-2026-2"]


def test_lusofona_resposta_diferente_interrompe():
    with pytest.raises(ValueError, match="Verificar o site"):
        lusofona.ler_resposta({"data": {}, "error": 0}, HOJE)


def test_catolica_iep():
    # O concurso ainda aparece em "Concursos Abertos", mas o prazo foi em janeiro.
    assert catolica_iep.ler_lista(ler("catolica_iep.html"), HOJE) == []
    [vaga] = catolica_iep.ler_lista(ler("catolica_iep.html"), "2026-01-15")
    comum.validar(vaga)
    assert (vaga["id"], vaga["prazo"], vaga["data_abertura"]) == (
        "catolica-iep-0002-2026", "2026-01-30", "")
    assert vaga["link_oficial"] == "https://iep.lisboa.ucp.pt/pt-pt/asset/20921/file"
    assert descobrir_areas(vaga["area"], vaga["titulo"]) == ["Ciências sociais"]


def test_catolica_prazo_sem_ano_avisa_e_nao_inventa(capsys):
    pagina = ler("catolica_iep.html").replace("30 de janeiro de 2026", "30 de janeiro")
    assert catolica_iep.ler_lista(pagina, "2026-01-15") == []
    assert "sem ano" in capsys.readouterr().err


def programa(pagina, programas, ler_datas, hoje, qual=0):
    endereco = list(programas)[qual]
    return fundacoes.ler_programa(
        ler(pagina), endereco, programas[endereco], "Fundação", ler_datas, hoje)


def test_la_caixa():
    argumentos = "la_caixa.html", fundacoes.LA_CAIXA, fundacoes.datas_la_caixa
    vaga = programa(*argumentos, HOJE)
    comum.validar(vaga)
    assert (vaga["data_abertura"], vaga["prazo"]) == ("", "2027-01-12")
    assert descobrir_areas(vaga["area"], vaga["titulo"]) == [
        "Ciências exatas e naturais", "Ciências médicas e da saúde", "Engenharia e tecnologia"]
    assert programa(*argumentos, "2027-01-13") is None


def test_gulbenkian():
    vaga = programa("gulbenkian.html", fundacoes.GULBENKIAN, fundacoes.datas_gulbenkian, HOJE)
    comum.validar(vaga)
    assert (vaga["data_abertura"], vaga["prazo"]) == ("2026-12-01", "2027-01-29")


def test_oriente_so_entra_quando_abre():
    argumentos = "oriente.html", fundacoes.ORIENTE, fundacoes.datas_oriente
    assert programa(*argumentos, "2026-12-31", qual=1) is None
    vaga = programa(*argumentos, "2027-01-01", qual=1)
    comum.validar(vaga)
    assert (vaga["data_abertura"], vaga["prazo"]) == ("2027-01-01", "2027-01-31")
    assert descobrir_areas(vaga["area"], vaga["titulo"]) == [
        "Ciências sociais", "Humanidades e artes"]


def test_ids_das_fundacoes_nao_se_repetem():
    ids = set()
    for pagina, programas, ler_datas, hoje in (
            ("la_caixa.html", fundacoes.LA_CAIXA, fundacoes.datas_la_caixa, HOJE),
            ("gulbenkian.html", fundacoes.GULBENKIAN, fundacoes.datas_gulbenkian, HOJE),
            ("oriente.html", fundacoes.ORIENTE, fundacoes.datas_oriente, "2027-01-10")):
        ids |= {programa(pagina, programas, ler_datas, hoje, i)["id"]
                for i in range(len(programas))}
    assert len(ids) == 8


@pytest.mark.parametrize("ler_lista", [
    lambda html: catolica_iep.ler_lista(html, HOJE),
    *[lambda html, datas=datas: fundacoes.ler_programa(
        html, "https://x.pt/a/b", ("n", "a", "desconhecido"), "F", datas, HOJE)
      for datas in (fundacoes.datas_la_caixa, fundacoes.datas_gulbenkian,
                    fundacoes.datas_oriente)]])
def test_pagina_diferente_interrompe(ler_lista):
    with pytest.raises(ValueError, match="Verificar o site"):
        ler_lista("<p>Novo portal</p>")
