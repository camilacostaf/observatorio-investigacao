"""Testes do Diário da República.

Os textos seguem o modelo dos atos de 22/12/2026. Não guardamos o RSS original
porque ele traz nomes de pessoas; os nomes aqui são inventados.
"""

import httpx
import pytest

from coletores import comum
from coletores import diario_republica as dr

HOJE = "2026-12-23"


def rss(*atos):
    itens = "".join(
        f"<item><title>{titulo}  -  Diário da República n.º 246/2026</title>"
        f"<description><![CDATA[\n   {texto}]]></description>"
        f"<link><![CDATA[https://diariodarepublica.pt/dr/detalhe/aviso/{n}-2026-1]]></link></item>"
        for n, (titulo, texto) in enumerate(atos))
    return (f"<rss><channel><description>Série II - 2026-12-22</description>{itens}"
            f"</channel></rss>").encode()


def test_le_um_concurso():
    [vaga] = dr.ler_rss(rss(("Edital n.º 1/2026",
        "Universidade de Lisboa - Faculdade de Letras Concurso documental internacional "
        "para recrutamento de um professor auxiliar, na área de Estudos Alemães.")), HOJE)
    comum.validar(vaga)
    assert vaga["id"] == "dr-aviso-0-2026-1"
    assert vaga["instituicao"] == "Universidade de Lisboa"
    assert vaga["unidade"] == "Faculdade de Letras"
    assert vaga["titulo"].startswith("Concurso documental")
    assert vaga["vinculo"] == "docência"
    assert (vaga["data_abertura"], vaga["prazo"]) == ("2026-12-22", "")


@pytest.mark.parametrize("texto, vinculo", [
    ("Universidade do Minho Procedimento concursal para recrutamento de um investigador "
     "doutorado de nível inicial.", "contrato"),
    ("Universidade de Coimbra Abertura do procedimento concursal para um técnico superior.", "outro"),
    ("Universidade de Évora Abertura de concurso para atribuição de uma bolsa de investigação, "
     "ao abrigo do Regulamento de Bolsas de Investigação da FCT.", "bolsa"),
])
def test_descobre_o_vinculo(texto, vinculo):
    [vaga] = dr.ler_rss(rss(("Aviso n.º 1/2026", texto)), HOJE)
    assert vaga["vinculo"] == vinculo


@pytest.mark.parametrize("titulo, texto", [
    ("Aviso n.º 1", "Universidade X Homologação da lista unitária de ordenação final do procedimento concursal."),
    ("Despacho n.º 1", "Universidade X Contratação da Doutora Fulana de Tal, após concurso, como professora."),
    ("Aviso n.º 1", "Agrupamento de Escolas X Abertura de procedimento concursal para assistente técnico."),
    ("Anúncio de procedimento n.º 1", "Universidade X Concurso público para compra de microscópios."),
    ("Regulamento n.º 1", "Universidade X Regulamento de Bolsas de Investigação."),
])
def test_ignora_o_que_nao_abre_vaga(titulo, texto):
    assert dr.ler_rss(rss((titulo, texto)), HOJE) == []


def test_rss_vazio_ou_fora_do_ar_interrompe():
    with pytest.raises(ValueError, match="sem atos"):
        dr.ler_rss(rss(), HOJE)
    fora = httpx.Client(transport=httpx.MockTransport(lambda pedido: httpx.Response(503)))
    with pytest.raises(httpx.HTTPStatusError):
        dr.coletar(HOJE, fora, pausa=0)
