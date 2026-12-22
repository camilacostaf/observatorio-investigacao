"""Testes da NOVA FCT com páginas de 22/12/2026."""

from pathlib import Path

import httpx
import pytest

from coletores import comum, nova_fct
from limpeza import achar_repetidas, descobrir_areas

PAGINAS = Path(__file__).parent / "paginas"
HOJE = "2026-12-22"
HTML = {n: (PAGINAS / f"nova_fct_{n}.html").read_text(encoding="utf-8")
        for n in ("docentes", "investigadores")}


def test_visita_as_duas_listas():
    cliente = httpx.Client(transport=httpx.MockTransport(
        lambda p: httpx.Response(200, text=HTML[p.url.path.split("/")[-1]])))
    [vaga] = nova_fct.coletar(HOJE, cliente, pausa=0)
    comum.validar(vaga)
    assert vaga["id"] == "nova-fct-edital-1529-2026"
    assert vaga["titulo"].endswith("Solventes Eutéticos (Ref. Edital n.º 1529/2026)")
    assert (vaga["vinculo"], vaga["prazo"]) == ("docência", "2027-01-22")
    assert descobrir_areas(vaga["area"], vaga["titulo"]) == ["Engenharia e tecnologia"]


def test_encerrada_fica_de_fora_e_lista_vazia_e_zero():
    assert nova_fct.ler_lista(HTML["docentes"], "docentes", "2027-01-23") == []
    assert nova_fct.ler_lista(HTML["investigadores"], "investigadores", HOJE) == []


def test_mudancas_interrompem():
    with pytest.raises(ValueError, match="Verificar o site"):
        nova_fct.ler_lista("<html></html>", "docentes", HOJE)
    with pytest.raises(ValueError, match="não encontrei o prazo"):
        nova_fct.ler_lista(HTML["docentes"].replace("até dia", "desde"), "docentes", HOJE)


def test_e_ligada_ao_diario():
    [vaga] = nova_fct.ler_lista(HTML["docentes"], "docentes", HOJE)
    diario = vaga | {"id": "dr-edital-1529-2026-1207000001", "titulo": "Concurso", "fonte": "DR"}
    assert achar_repetidas([vaga, diario]) == {diario["id"]: vaga["id"]}
