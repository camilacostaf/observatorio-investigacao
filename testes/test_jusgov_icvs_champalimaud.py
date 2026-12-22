"""JusGov, ICVS e Fundação Champalimaud (páginas de 22/12/2026)."""

import json
from pathlib import Path

import httpx
import pytest

from coletores import champalimaud, comum
from coletores.minho_centros import ICVS, JUSGOV
from limpeza import descobrir_areas

PAGINA = Path(__file__).parent / "paginas" / "jusgov.html"


@pytest.mark.parametrize("texto, datas", [
    ("22/12/2026 at 5pm Lisbon time", ["2026-12-22"]),
    ("30 November 2026 – 14 December 2026", ["2026-11-30", "2026-12-14"]),
    ("November 30 th , 2026", ["2026-11-30"]), ("May 4 th, 2026", ["2026-05-04"]),
    ("December 07th, 2026,", ["2026-12-07"]), ("15 Dec. 2026", ["2026-12-15"]),
    ("whenever filled", []), ("", [])])
def test_datas_em_ingles(texto, datas):
    assert comum.achar_datas_em_ingles(texto) == datas


def coletar(centro, conteudo, hoje):
    cliente = httpx.Client(transport=httpx.MockTransport(
        lambda pedido: httpx.Response(200, text=conteudo)))
    vagas = centro.coletar(hoje, cliente, pausa=0)
    for vaga in vagas:
        comum.validar(vaga)
    return vagas


def test_jusgov_so_as_vagas_atuais():
    html = PAGINA.read_text(encoding="utf-8")
    vagas = coletar(JUSGOV, html, "2026-11-20")
    # A caixa "Antiga" tem prazo, mas está em "Past Opportunities".
    assert [v["id"] for v in vagas] == ["jusgov-juscrim-bi-d-2026-1", "jusgov-dh-bi-d-2026-1"]
    vaga = vagas[1]
    assert vaga["titulo"] == (
        "Bolsa de Investigação de Doutoramento (BID), no âmbito do Doutoramento em Ciências "
        "Jurídicas ou do Doutoramento em Ciências Criminais (Ref. DH/BI-D/2026(1))")
    assert (vaga["vinculo"], vaga["prazo"]) == ("bolsa", "2026-11-30")
    assert vaga["link_oficial"].endswith(".pdf")
    assert descobrir_areas(vaga["area"], vaga["titulo"]) == ["Ciências sociais"]
    assert coletar(JUSGOV, html, "2026-12-01") == []


def test_jusgov_pagina_diferente_da_erro():
    with pytest.raises(ValueError, match="JusGov"):
        coletar(JUSGOV, "<h3>Current Opportunities</h3>", "2026-11-20")


def anuncio(numero, resumo, texto, data="2026-11-12"):
    return {"id": numero, "date": f"{data}T10:00:00", "link": f"https://icvs.uminho.pt/job/{numero}/",
            "excerpt": {"rendered": f"<p>{resumo}</p>"}, "content": {"rendered": f"<p>{texto}</p>"}}


PRAZO = "until the deadline for the submission of the applications, namely November 30 <sup>th</sup> , 2026"


def ler_icvs(*anuncios, hoje="2026-11-20"):
    return coletar(ICVS, json.dumps(anuncios), hoje)


def test_icvs_bolsa_e_contrato():
    bolsa, contrato = ler_icvs(
        anuncio(1, "ICVS/EMED announces the award of 1 (one) Research Fellowship for Master "
                   "Enrolled in a Non-Academic Degree Course | Ref. ICVS_BI_2026_032(1)", PRAZO),
        anuncio(2, "ICVS – Life and Health Sciences Research Institute – is looking for 1 (one) "
                   "doctoral researcher of initial level",
                "Reference CTTI-PI-42/26-ICVS(1), in the scientific area of Health Sciences, "
                + PRAZO))
    assert bolsa["titulo"] == ("Research Fellowship for Master Enrolled in a Non-Academic Degree "
                               "Course (Ref. ICVS_BI_2026_032(1))")
    assert (bolsa["vinculo"], bolsa["grau_exigido"], bolsa["prazo"]) == (
        "bolsa", "mestrado", "2026-11-30")
    # A referência serve para não repetir o contrato que também sai no portal do Minho.
    assert contrato["titulo"] == "Doctoral researcher of initial level (Ref. CTTI-PI-42/26-ICVS(1))"
    assert (contrato["vinculo"], contrato["area"]) == ("contrato", "Health Sciences")


def test_icvs_nao_guarda_nomes_nem_tecnicos():
    vagas = ler_icvs(
        anuncio(3, "ICVS/EMED announces the opening of a Pool of Interested Candidates for Invited "
                   "Assistant Researcher. Applications: 10 Nov 2026 until 14 Dec 2026",
                "Scientific Area: Biomedical Sciences Project: X Supervisor: Maria Exemplo "
                "Dates for application: 10 November 2026 – 14 December 2026"),
        anuncio(4, "ICVS announces the award of 1 (one) Laboratory Technician", PRAZO))
    assert [v["prazo"] for v in vagas] == ["2026-12-14"]
    assert vagas[0]["area"] == "Biomedical Sciences"
    assert "Exemplo" not in str(vagas)


def test_icvs_sem_prazo_avisa_so_se_for_recente(capsys):
    assert ler_icvs(anuncio(5, "Recente sem data", "x"),
                    anuncio(6, "Velha sem data", "x", data="2025-01-01")) == []
    erros = capsys.readouterr().err
    assert "Recente" in erros and "Velha" not in erros


def oferta(numero, titulo, categoria, data="14 Dec. 2026", area="161"):
    return {"id": numero, "url": f"https://www.fchampalimaud.org/offers/{numero}",
            "title": titulo, "date": data, "area": {"id": area}, "category": categoria}


def ficha(tipo, fecho, campo="Neurosciences"):
    return (f"<p><u>Number and type of fellowships or contracts to be awarded:</u> {tipo}<br/>"
            f"<u>Application closing date:</u> {fecho}<br/>"
            f"<u>Required Education Level:</u> PhD</p>"
            f"<p>Research Field: {campo}<br/> Education Level: PhD or equivalent</p>")


def ler_champalimaud(ofertas, paginas, hoje="2026-12-22"):
    abertas = []

    def responder(pedido):
        if pedido.method == "POST":
            return httpx.Response(200, json={"data": ofertas})
        abertas.append(pedido.url.path.split("/")[-1])
        return httpx.Response(200, text=paginas[abertas[-1]])

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    vagas = champalimaud.coletar(hoje, cliente, pausa=0)
    for vaga in vagas:
        comum.validar(vaga)
    return vagas, abertas


def test_champalimaud_escolhe_so_investigacao():
    vagas, abertas = ler_champalimaud(
        [oferta("1", "Postdoctoral Researcher", "Postdoctoral Positions"),
         oferta("2", "Research Technician", "Research Technicians"),
         oferta("3", "Enfermeiros", "Nurse", area="160"),
         oferta("4", "Junior Psychologist", "Scientific Research"),
         oferta("5", "Senior Computational Biologist", "Scientific Research"),
         oferta("6", "Post-Doctoral Researcher", "Postdoctoral Positions", data="26 Jan. 2023"),
         oferta("7", "Postdoctoral Researcher", "Postdoctoral Positions")],
        {"1": ficha("1 fellowship", "22/12/2026 at 5pm Lisbon time"),
         "4": ficha("1 employment contract", "29/12/2026 until 5pm"),
         "5": ficha("1 fellowship", "whenever filled", "Computer science"),
         "7": ficha("1 employment contract", "December 21, 2026")})
    assert abertas == ["1", "4", "5", "7"]  # técnicos, clínica e a de 2023 nem são abertas
    assert [(v["id"], v["prazo"], v["vinculo"], v["grau_exigido"]) for v in vagas] == [
        ("champalimaud-1", "2026-12-22", "bolsa", "doutoramento"),
        ("champalimaud-5", "", "bolsa", "doutoramento")]
    assert vagas[1]["area"] == "Computer science"


def test_champalimaud_sem_prazo_legivel_ou_lista_vazia(capsys):
    assert ler_champalimaud([oferta("1", "PhD Position", "Fellowship")], {"1": "<p>...</p>"})[0] == []
    assert "sem prazo legível" in capsys.readouterr().err
    with pytest.raises(ValueError, match="Champalimaud"):
        ler_champalimaud([], {})
