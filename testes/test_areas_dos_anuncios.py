"""A área que só aparece no anúncio ou no edital (frases verdadeiras de 22/12/2026)."""

import httpx
import pytest

import banco
from coletores.comum import CAMPOS
from coletores.editais import achar_area, achar_grau, completar, juntar_palavras, ler_anuncio
from limpeza import ENGENHARIA, EXATAS, SOCIAIS, descobrir_areas


@pytest.mark.parametrize("texto, area", [
    ("1.ÁREA CIENTÍFICA Engenharia Química 2.REQUISITOS DE ADMISSÃO Perfil",
     "Engenharia Química"),
    ("Área científica: Engenharia Materiais . Destinatários: Mestres em Engenharia",
     "Engenharia Materiais"),
    ("Scientific Area(s): Computational Biology Fellowship recipients / Admission",
     "Computational Biology"),
    ("na área cientíﬁca de Engenharia química Orientador Cientíﬁco: Fulana",
     "Engenharia química"),
    ("Área Científica Genérica: Geografia Física Área Científica Específica: Climatologia "
     "Urbana, Ecologia Urbana ou áreas afins Requisitos de admissão Licenciatura",
     "Geografia Física; Climatologia Urbana, Ecologia Urbana ou áreas afins"),
    ("Doutoramento na área científica do projeto. Destinatários: mestres", "a confirmar"),
    ("Área científica: " + "x" * 300 + " Destinatários: mestres", "a confirmar"),
    ("Bolsa sem área escrita", "a confirmar")])
def test_achar_area(texto, area):
    assert achar_area(juntar_palavras(texto)) == area


def test_geografia_fisica_e_ciencia_natural():
    assert descobrir_areas("Geografia Física; Climatologia Urbana", "") == [EXATAS]
    assert descobrir_areas("Geografia", "") == [SOCIAIS]
    assert descobrir_areas("Intelige ncia Artificial", "") == [EXATAS]  # acento perdido no PDF
    assert descobrir_areas("Laboratório de Software Confiável", "") == [EXATAS]
    assert descobrir_areas("Engenharia de Software", "") == [ENGENHARIA]


def test_nao_abre_atas_nem_listas():
    pagina = """<a href="/u/ata_1.pdf">Ata n.º 1</a><a href="/u/lista.pdf">Candidatos</a>
                <a href="/u/edital_x.pdf">EDITAL</a>"""
    assert ler_anuncio(httpx.Response(200, text=pagina))[1] == "/u/edital_x.pdf"


def vaga(id, area="a confirmar"):
    return {"id": id, "titulo": id, "area": area, "fonte": "Teste",
            "grau_exigido": "desconhecido" if area == "a confirmar" else "mestrado",
            "link_oficial": f"https://exemplo.pt/{id}"}


def test_completar_areas_segue_o_edital_e_tolera_falhas(capsys):
    pedidos = []

    def responder(pedido):
        pedidos.append(pedido.url.path)
        paginas = {"/a": '<a href="/edital.pdf">EDITAL</a>',
                   "/edital.pdf": "Área científica: Sociologia. Destinatários: "
                                  "Titular de grau de Mestre em Sociologia"}
        texto = paginas.get(pedido.url.path)
        return httpx.Response(200, text=texto) if texto else httpx.Response(500)

    with httpx.Client(transport=httpx.MockTransport(responder)) as cliente:
        vagas = completar([vaga("a"), vaga("b"), vaga("c", "Direito")], cliente, 0,
                                abrir_edital=True)
    assert [v["area"] for v in vagas] == ["Sociologia", "a confirmar", "Direito"]
    assert [v["grau_exigido"] for v in vagas] == ["mestrado", "desconhecido", "mestrado"]
    assert pedidos == ["/a", "/edital.pdf", "/b"]  # quem já tem tudo não é aberto
    assert "não consegui abrir o anúncio de b" in capsys.readouterr().err


def test_banco_nao_perde_a_area_que_ja_tinha():
    base = dict.fromkeys(CAMPOS, "") | {
        "id": "a", "titulo": "Bolsa", "vinculo": "bolsa", "grau_exigido": "desconhecido",
        "prazo": "2027-01-10", "link_oficial": "https://exemplo.pt", "fonte": "Teste"}
    conexao = banco.abrir(":memory:")
    lidas = []
    for dia, area in (("2027-01-01", "a confirmar"), ("2027-01-02", "Sociologia"),
                      ("2027-01-03", "a confirmar"), ("2027-01-04", "Direito")):
        banco.guardar(conexao, "Teste", dia, [
            base | {"area": area, "primeira_vez_visto": dia, "ultima_vez_visto": dia}])
        lidas.append(conexao.execute("SELECT area FROM vagas").fetchone()[0])
    conexao.close()
    assert lidas == ["a confirmar", "Sociologia", "Sociologia", "Direito"]
