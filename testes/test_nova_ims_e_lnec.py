"""NOVA IMS e LNEC (páginas de 22/12/2026)."""

from pathlib import Path

import httpx
import pytest

from coletores import comum, lnec, nova_ims
from coletores.diario_republica import converter
from limpeza import achar_repetidas, descobrir_areas
from testes.test_politecnica_beja import criar_pdf

PAGINA = Path(__file__).parent / "paginas" / "nova_ims.html"
HOJE = "2026-12-22"
EDITAL = [
    "1/4 Edital n.º 1553/2026 07-12-2026 N.º 236 2.ª série UNIVERSIDADE NOVA DE LISBOA",
    "faz saber que está aberto concurso pelo prazo de 30 dias úteis, a contar do dia",
    "imediato ao da publicação do presente Edital no Diário da República"]


def coletar_ims(edital=EDITAL, hoje=HOJE):
    pedidos = []

    def responder(pedido):
        pedidos.append(pedido.url.path)
        if pedido.url.path.endswith(".pdf"):
            return httpx.Response(200, content=criar_pdf(edital))
        return httpx.Response(200, text=PAGINA.read_text(encoding="utf-8"))

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    return nova_ims.coletar(hoje, cliente, pausa=0), pedidos


def test_ims_so_docentes_com_prazo_calculado():
    vagas, pedidos = coletar_ims()
    for vaga in vagas:
        comum.validar(vaga)
    assert [v["id"] for v in vagas] == [
        "novaims-edital-1419-2026", "novaims-edital-1418-2026", "novaims-edital-1553-2026"]
    assert vagas[2]["titulo"].endswith("Estatística (Ref. Edital n.º 1553/2026)")
    assert (vagas[2]["data_abertura"], vagas[2]["prazo"]) == ("2026-12-07", "2027-01-21")
    assert descobrir_areas(vagas[2]["area"], vagas[2]["titulo"]) == [
        "Ciências exatas e naturais"]
    # As seis vagas técnicas nem chegam a ser abertas.
    assert len(pedidos) == 4


def test_ims_fechada_ou_sem_prazo_legivel(capsys):
    assert coletar_ims(hoje="2027-01-22")[0] == []
    assert coletar_ims(edital=["Edital sem datas"])[0] == []
    assert "sem prazo legível" in capsys.readouterr().err


def test_ims_vaga_de_investigacao_sem_edital_avisa(capsys):
    html = """<div class="content__copy"><ul><li>Função a desempenhar: Investigador auxiliar</li>
        <li><a href="/media/x/aviso.pdf">CT_IMS_01</a></li></ul></div>"""
    assert nova_ims.ler_lista(html) == []
    assert "Investigador auxiliar" in capsys.readouterr().err


def test_ims_pagina_diferente_da_erro():
    with pytest.raises(ValueError, match="NOVA IMS"):
        nova_ims.ler_lista("<title>Manutenção</title>")


def concurso(titulo, *linhas, criado="2026-12-07", links=()):
    """Um concurso no formato do LNEC. Cada link é (texto, endereço)."""
    blocos = [{"text": linha, "entityRanges": []} for linha in linhas]
    ligacoes = {}
    for numero, (texto, url) in enumerate(links):
        blocos.append({"text": texto, "entityRanges": [
            {"offset": 0, "length": len(texto), "key": numero}]})
        ligacoes[str(numero)] = {"data": {"url": url}}
    return {"_id": "abc", "createdAt": f"{criado}T10:00:00.000Z", "title": {"pt": titulo},
            "description": {"pt": {"blocks": blocos, "entityMap": ligacoes}}}


def ler_lnec(*concursos, hoje=HOJE):
    return lnec.ler_lista({"documents": list(concursos)}, "https://pagina", hoje)


def test_lnec_bolsa():
    uploads = "https://www.lnec.pt/uploads/"
    [vaga] = ler_lnec(concurso(
        "Concurso para atribuição de uma bolsa de investigação (BI) no âmbito do AQUALEARN",
        "Receção de candidaturas até 29 de dezembro de 2026.",
        links=[("EURAXESS", uploads + "e.pdf"), ("Aviso BI Lic Aqualearn", uploads + "a.pdf"),
               ("Lista admitidos", uploads + "l.pdf")]))
    comum.validar(vaga)
    assert (vaga["vinculo"], vaga["data_abertura"], vaga["prazo"]) == (
        "bolsa", "2026-12-07", "2026-12-29")
    assert vaga["link_oficial"] == uploads + "a.pdf"


def test_lnec_prazo_prolongado_vale_o_ultimo():
    dados = concurso("Concurso para investigador(a) auxiliar",
                     "Receção de candidaturas até 17 de dezembro de 2026",
                     "Receção de candidaturas até 4 de janeiro de 2027")
    assert ler_lnec(dados)[0]["prazo"] == "2027-01-04"
    assert ler_lnec(dados)[0]["link_oficial"] == "https://pagina"
    assert ler_lnec(dados, hoje="2027-01-05") == []


def test_lnec_prazo_impossivel_avisa(capsys):
    # Aconteceu num concurso de outubro de 2026.
    assert ler_lnec(concurso("Concurso para investigador(a) auxiliar",
                             "Receção de candidaturas até 17 de novembro de 2026",
                             "Receção de candidaturas até 4 de dezembro de 2006",
                             criado="2026-10-06")) == []
    assert "prazo impossível (4 de dezembro de 2006)" in capsys.readouterr().err


def test_lnec_tecnicos_e_assistentes_ficam_de_fora():
    prazo = "Receção de candidaturas até 29 de dezembro de 2026"
    assert ler_lnec(
        concurso("Concurso para recrutamento de seis técnicos superiores", prazo),
        concurso("Concurso para seis Assistentes Técnicos na área de Experimentação", prazo),
        concurso("Concurso para Especialista de Sistemas e Tecnologias de Informação", prazo),
    ) == []


def test_lnec_investigador_nao_repete_o_diario():
    [vaga] = ler_lnec(concurso(
        "Concurso IA NCE", "Procedimento para recrutamento de um investigador auxiliar",
        "Receção de candidaturas até 4 de janeiro de 2027",
        "O aviso de concurso n.º 26124/2026/2 substitui o aviso nº 24440/2026/2",
        "DR Aviso 26124/2026/2"))
    assert vaga["vinculo"] == "contrato"
    assert vaga["titulo"] == "Concurso IA NCE (Ref. Aviso n.º 26124/2026)"
    diario = converter("Laboratório Nacional de Engenharia Civil, I. P. Recrutamento de "
                       "investigador auxiliar",
                       "https://dr/detalhe/aviso/26124-2026-1", HOJE, HOJE)
    assert achar_repetidas([vaga, diario]) == {diario["id"]: vaga["id"]}


def test_lnec_lista_vazia_da_erro():
    with pytest.raises(ValueError, match="LNEC"):
        lnec.ler_lista({"documentsCount": 0, "documents": []}, "https://pagina", HOJE)


def test_lnec_area_vem_do_aviso(capsys):
    def coletar(resposta_do_aviso):
        def responder(pedido):
            if pedido.url.path.startswith("/uploads"):
                return resposta_do_aviso
            return httpx.Response(200, json={"documents": [concurso(
                "Concurso para uma bolsa de investigação (BI)",
                "Receção de candidaturas até 29 de dezembro de 2026",
                links=[("Aviso BI", "https://www.lnec.pt/uploads/a.pdf")])]})
        cliente = httpx.Client(transport=httpx.MockTransport(responder))
        return lnec.coletar(HOJE, cliente, pausa=0)[0]["area"]

    aviso = criar_pdf(["4 – Área científica 4 – Scientific area", "Barragens Dams",
                       "5 - Duração 5 - Duration A bolsa terá"])
    area = coletar(httpx.Response(200, content=aviso))
    assert area == "Barragens Dams"
    assert descobrir_areas(area, "Bolsa") == ["Engenharia e tecnologia"]
    assert coletar(httpx.Response(404)) == "a confirmar"
    assert "aviso indisponível" in capsys.readouterr().err
