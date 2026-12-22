"""Testes do Diário da República.

Os textos seguem o modelo dos atos de 22/12/2026. Não guardamos o RSS original
porque ele traz nomes de pessoas; os nomes aqui são inventados.
"""

import io

import httpx
import pytest
from pypdf import PdfWriter
from pypdf.constants import UserAccessPermissions

from coletores import comum
from coletores import diario_republica as dr
from coletores.editais import achar_dias_uteis, ler_pdf
from testes.test_politecnica_beja import criar_pdf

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


# O prazo e a área, no PDF da edição ------------------------------------------

ATOS = dr.separar_atos([
    "PARTE E Universidade do Minho Aviso (extrato) n.º 31326/2026/2 Procedimento concursal",
    "1/2 Aviso (extrato) n.º 31326/2026/2 22-12-2026 abertura, pelo prazo de 10 dias úteis, a "
    "contar da presente publicação, de procedimento concursal na área científica de Engenharia "
    "Civil com a ref.ª CTTI-1.",
    "2/2 Aviso (extrato) n.º 31326/2026/2 22-12-2026 fim",
    "1/1 Despacho (extrato) n.º 5/2026 22-12-2026 pelo prazo de dez dias úteis a contar da data "
    "da publicação integral do aviso na Bolsa de Emprego Público (BEP)."])


def vaga_do_diario(ato, titulo="Procedimento concursal"):
    return {"id": f"dr-{ato}-1207007432", "titulo": titulo, "data_abertura": "2026-12-22",
            "area": "a confirmar", "prazo": ""}


def test_prazo_e_area_vem_do_texto_do_ato():
    assert set(ATOS) == {"aviso-extrato-31326-2026", "despacho-extrato-5-2026"}
    vaga = vaga_do_diario("aviso-extrato-31326-2026")
    dr.completar(vaga, ATOS)
    # Dois concursos de Coimbra publicados neste dia, com 10 dias úteis, fecham a 07/01.
    assert (vaga["prazo"], vaga["area"]) == ("2027-01-07", "Engenharia Civil")


def test_area_do_titulo_vale_mais():
    vaga = vaga_do_diario("aviso-extrato-31326-2026", "Concurso na área de Estudos Alemães.")
    dr.completar(vaga, ATOS)
    assert vaga["area"] == "a confirmar"  # a limpeza lê a do título


@pytest.mark.parametrize("ato", ["despacho-extrato-5-2026", "edital-9-2026"])
def test_sem_certeza_o_prazo_fica_vazio(ato):
    vaga = vaga_do_diario(ato)
    dr.completar(vaga, ATOS)
    assert (vaga["prazo"], vaga["area"]) == ("", "a confirmar")


@pytest.mark.parametrize("frase, dias", [
    ("pelo prazo de dez dias úteis a contar do dia útil imediato ao da publicação", 10),
    ("no prazo de 30 (trinta) dias úteis, contados a partir da data de publicação", 30),
    ("prazo de 10 dias úteis após a receção da notificação", None),
    ("prazo de 15 dias seguidos a contar da publicação", None)])
def test_dias_uteis(frase, dias):
    assert achar_dias_uteis(frase) == dias


def test_sem_a_edicao_as_vagas_continuam(capsys):
    feed = rss(("Edital n.º 1/2026", "Universidade de Lisboa Concurso para professor auxiliar."))
    feed = feed.replace(b"246/2026<", "246/2026, Série II de 2026-12-22<".encode())
    pedidos = []

    def responder(pedido):
        pedidos.append(str(pedido.url))
        return httpx.Response(200, content=feed) if "rss" in str(pedido.url) else httpx.Response(404)

    [vaga] = dr.coletar(HOJE, httpx.Client(transport=httpx.MockTransport(responder)), pausa=0)
    assert vaga["prazo"] == "" and "indisponível" in capsys.readouterr().err
    assert pedidos[1].endswith("/gratuitos/2s/2026/12/2S246A0000S00.pdf")


@pytest.mark.parametrize("permissao, le", [(True, True), (False, False)])
def test_so_le_pdf_que_autoriza_copiar(permissao, le):
    escritor = PdfWriter(clone_from=io.BytesIO(criar_pdf(["Edital"])))
    permissoes = UserAccessPermissions.PRINT
    if permissao:
        permissoes |= UserAccessPermissions.EXTRACT
    escritor.encrypt("", "dono", permissions_flag=permissoes, algorithm="AES-128")
    arquivo = io.BytesIO()
    escritor.write(arquivo)
    assert ("Edital" in ler_pdf(arquivo.getvalue())) is le
