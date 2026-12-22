"""Testes das bolsas de Beja, com páginas de 22/12/2026.

O edital verdadeiro tem os nomes do júri. Por isso o teste usa só as frases que lemos,
num PDF de uma página escrito aqui.
"""

from pathlib import Path

import httpx
import pytest

from coletores import comum
from coletores import politecnica_beja as beja
from limpeza import descobrir_areas

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"
FRASES = [
    "UNIDADES: Escola Superior Agrária DATA (16/12/2026)",
    "Área Científica: Química Ambi-",
    "ental Requisitos de admissão: Mestrado",
    "O concurso encontra-se aberto no período de 21/12/2026 a 06/01/2027, prazo de"]


def ler(nome):
    return (PAGINAS / nome).read_text(encoding="utf-8")


def criar_pdf(linhas):
    texto = " ".join(f"({linha.replace('(', r'\(').replace(')', r'\)')}) Tj T*" for linha in linhas)
    conteudo = f"BT /F1 12 Tf 14 TL 50 700 Td {texto} ET".encode("cp1252")
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R"
        b" /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(conteudo), conteudo),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    pdf, posicoes = b"%PDF-1.4\n", []
    for numero, objeto in enumerate(objetos, 1):
        posicoes.append(len(pdf))
        pdf += b"%d 0 obj\n%s\nendobj\n" % (numero, objeto)
    inicio = len(pdf)
    pdf += b"xref\n0 6\n0000000000 65535 f \n"
    pdf += b"".join(b"%010d 00000 n \n" % posicao for posicao in posicoes)
    return pdf + b"trailer << /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % inicio


def coletar(edital):
    pedidos = []

    def responder(pedido):
        pedidos.append(str(pedido.url))
        if pedido.url.path.endswith(".pdf"):
            return httpx.Response(200, content=edital)
        pagina = "upbeja_70.html" if "DispForm" in str(pedido.url) else "upbeja.html"
        return httpx.Response(200, text=ler(pagina))

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    return beja.coletar("2027-01-05", cliente, pausa=0), pedidos


def test_so_abre_as_bolsas_mexidas_ha_pouco():
    assert [numero for numero, _, _ in beja.ler_lista(ler("upbeja.html"), HOJE)] == ["70", "69"]


def test_do_pdf_ate_a_vaga():
    [vaga], pedidos = coletar(criar_pdf(FRASES))
    comum.validar(vaga)
    assert vaga["titulo"] == (
        "Bolsa de Investigação, projeto ENGAGE (Ref. Despacho n.º 269/RT.UPBeja/2026)")
    assert (vaga["data_abertura"], vaga["prazo"]) == ("2026-12-21", "2027-01-06")
    assert vaga["unidade"] == "Escola Superior Agrária"
    assert vaga["area"] == "Química Ambiental"  # a palavra vinha cortada no fim da linha
    assert descobrir_areas(vaga["area"], "") == ["Ciências exatas e naturais"]
    assert len(pedidos) == 3 and "Edital_Desp_269" in pedidos[2]  # nenhum dos outros anexos


@pytest.mark.parametrize("edital", [b"isto nao e um PDF", criar_pdf(["Edital sem datas"])])
def test_edital_ilegivel_avisa_e_nao_inventa_prazo(edital, capsys):
    vagas, _ = coletar(edital)
    assert vagas == []
    assert "sem prazo legível" in capsys.readouterr().err


def test_prazo_por_extenso():
    texto = "aberto no período de 2 de novembro de 2026 a 13 de novembro de 2026, prazo"
    vaga = beja.montar_vaga("68", "Bolsa", "https://x", texto, "2026-11-13")
    assert (vaga["data_abertura"], vaga["prazo"]) == ("2026-11-02", "2026-11-13")
    assert beja.montar_vaga("68", "Bolsa", "https://x", texto, "2026-11-14") is None


def test_pagina_diferente_interrompe():
    with pytest.raises(ValueError):
        beja.ler_lista("<p>Site em manutenção</p>", HOJE)
