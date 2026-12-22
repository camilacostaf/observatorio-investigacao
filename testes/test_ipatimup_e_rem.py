"""Ipatimup e REM, do ISEG (páginas de 22/12/2026)."""

import json

import pytest

from coletores import comum, ipatimup, iseg_rem

HOJE = "2026-12-22"


def pagina_ipatimup(*ofertas):
    dados = {"component": "jobs/index", "props": {"jobs": [
        {"id": n, "title": titulo, "url": f"/emprego/{n}", "application_deadline": prazo,
         "reference": referencia} for n, (titulo, prazo, referencia) in enumerate(ofertas, 1)]}}
    return f'<script data-page="app" type="application/json">{json.dumps(dados)}</script>'


def test_ipatimup_so_investigacao_aberta(capsys):
    vagas = ipatimup.ler_lista(pagina_ipatimup(
        ("Assistente Técnico", "2027-01-08", None),  # a única vaga verdadeira desse dia
        ("Bolsa de Investigação para Mestre", "2027-01-08", "BI/2026/01"),
        ("Investigador Doutorado", "2026-12-22T00:00:00", None),
        ("Bolsa de Investigação antiga", "2026-12-21", None),
        ("Bolsa de Investigação sem data", None, None)), HOJE)
    for vaga in vagas:
        comum.validar(vaga)
    assert [(v["id"], v["vinculo"], v["prazo"]) for v in vagas] == [
        ("ipatimup-2", "bolsa", "2027-01-08"), ("ipatimup-3", "contrato", "2026-12-22")]
    assert vagas[0]["titulo"] == "Bolsa de Investigação para Mestre (Ref. BI/2026/01)"
    assert vagas[0]["link_oficial"] == "https://www.ipatimup.pt/emprego/2"
    assert "vaga sem prazo: Bolsa de Investigação sem data" in capsys.readouterr().err


def test_ipatimup_sem_vagas_ou_pagina_diferente():
    assert ipatimup.ler_lista(pagina_ipatimup(), HOJE) == []
    with pytest.raises(ValueError, match="Ipatimup"):
        ipatimup.ler_lista("<title>Emprego</title>", HOJE)


REM = """<h1>REM Vacancies</h1><p>There are currently no positions open.</p>
<h3>Past open positions (now closed)</h3><ul>
<li><a href="pdf/REM_JOB_033_2025.pdf">Research Fellowship MSc - 2022.09333.PTDC</a><br/>
  <strong>Closing date:</strong> 16/04/2025<br/></li>
<li><a href="pdf/REM_JOB_031_2024.pdf">Post-Doctoral Researcher - PTDC/GES-GCE/4046/2021</a><br/>
  <strong>Closing date:</strong> 15/01/2025<br/></li>
<li><a href="pdf/REM_ACTA_JOB_014_2021.pdf">Acta do Concurso (JOB 014)</a><br/>
  <strong>Closing date:</strong> <br/></li>
<li><a href="pdf/REM_JOB_014_2021.pdf">Recrutamento de um Gestor de Ciência</a><br/>
  <strong>Closing date:</strong> 04/07/2025<br/></li></ul>"""


def test_rem_vale_a_data_e_nao_a_secao():
    assert iseg_rem.ler_lista(REM, HOJE) == []
    vagas = iseg_rem.ler_lista(REM, "2025-01-10")  # como a página seria lida nesse dia
    for vaga in vagas:
        comum.validar(vaga)
    assert [(v["id"], v["vinculo"], v["prazo"]) for v in vagas] == [
        ("rem-033-2025", "bolsa", "2025-04-16"), ("rem-031-2024", "contrato", "2025-01-15")]
    assert vagas[0]["link_oficial"] == "https://rem.rc.iseg.ulisboa.pt/jobs/pdf/REM_JOB_033_2025.pdf"


def test_rem_pagina_diferente_da_erro():
    with pytest.raises(ValueError, match="REM"):
        iseg_rem.ler_lista("<title>REM</title>", HOJE)
