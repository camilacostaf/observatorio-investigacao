"""Coletor do Laboratório Nacional de Engenharia Civil (LNEC): bolsas e investigadores.

A página chega vazia e o navegador pede as listas em JSON. Pedimos as mesmas listas. O
robots.txt do LNEC permite. A área das bolsas só está no aviso em PDF.

Cada concurso traz também atas e listas de candidatos. Não as abrimos nem guardamos.
"""

import re
import sys
import time
from datetime import date

import httpx

from coletores.comum import DE_INVESTIGACAO, PAUSA_SEGUNDOS, criar_cliente, ler_data, limpar
from coletores.editais import achar_grau, ler_pdf

LISTAS = {  # página para o leitor: lista que ela mostra
    "https://www.lnec.pt/careers/bic": "6793778ab9b6db540d351cfb",
    "https://www.lnec.pt/careers/application_c": "671787663183565df1fdb66d",
}
# A primeira página tem os mais recentes. Vinte concursos cobrem mais de seis meses.
ENDERECO = "https://www.lnec.pt/api/documents/pagination/{lista}?page=1&limit=20"
FONTE = "LNEC"
ACEITA_ZERO = True  # as listas guardam os concursos antigos e servem de conferência

PRAZO = re.compile(r"candidaturas\b.*?\baté (?:ao dia |a )?(\d{1,2} de \w+ de \d{4})", re.I)
# "Aviso DR 22344 2026 2", "DR Aviso 26124/2026/2" ou "aviso de concurso n.º 26124/2026/2"
ATO = re.compile(r"\baviso\b[^\d/]{0,20}(\d{3,5})[ /](\d{4})\b", re.I)
AVISO = re.compile(r"^(DR )?Aviso\b", re.I)
# "4 – Área científica 4 – Scientific area Barragens Dams 5 – Duração": o aviso é bilingue.
AREA = re.compile(
    r"Área científica (?:\d+ ?[–-] ?Scientific area )?(.{3,200}?) \d+ ?[–-] ?Duração", re.I)
BOLSA = re.compile(r"\bbolsas? ", re.I)


def achar_prazo(blocos, criado_em, titulo):
    """O último prazo escrito é o que vale: os prolongamentos entram no fim do texto."""
    prazo = ""
    for texto in blocos:
        encontrado = PRAZO.search(texto)
        if not encontrado:
            continue
        try:
            data = ler_data(encontrado[1])
        except ValueError:
            data = ""
        if data < criado_em:  # já apareceu 2006 em vez de 2026
            print(f"AVISO: {FONTE}: prazo impossível ({encontrado[1]}) em {titulo[:100]}",
                  file=sys.stderr)
            continue
        prazo = data
    return prazo


def achar_aviso(descricao, pagina):
    """O link do aviso mais recente ou, se não houver, o da página."""
    endereco = pagina
    for bloco in descricao["blocks"]:
        for trecho in bloco["entityRanges"]:
            inicio = trecho["offset"]
            texto = bloco["text"][inicio:inicio + trecho["length"]].strip()
            ligacao = descricao["entityMap"].get(str(trecho["key"]), {})
            url = (ligacao.get("data") or {}).get("url") or ""
            if AVISO.search(texto) and url.startswith("https://www.lnec.pt/"):
                endereco = url
    return endereco


def ler_lista(dados, pagina, hoje):
    if not dados.get("documents"):
        raise ValueError(f"{FONTE}: lista vazia ou diferente em {pagina}. Verificar o site.")
    vagas = []
    for documento in dados["documents"]:
        titulo = limpar(documento["title"]["pt"])
        descricao = documento["description"]["pt"]
        blocos = [limpar(bloco["text"]) for bloco in descricao["blocks"]]
        # Há títulos só com siglas ("Concurso IA NCE"): o começo do texto esclarece.
        assunto = f"{titulo} {' '.join(blocos)[:300]}"
        bolsa = BOLSA.search(assunto)
        if not bolsa and not DE_INVESTIGACAO.search(assunto):
            continue
        criado_em = documento["createdAt"][:10]
        prazo = achar_prazo(blocos, criado_em, titulo)
        if prazo < hoje:  # inclui os poucos que não dizem o prazo
            continue
        atos = ATO.findall(" | ".join(blocos))
        if atos and not bolsa:
            titulo += " (Ref. Aviso n.º {}/{})".format(*atos[-1])
        vagas.append({
            "id": f"lnec-{documento['_id']}",
            "titulo": titulo,
            "instituicao": "Laboratório Nacional de Engenharia Civil",
            "unidade": "",
            "cidade": "Lisboa",
            "vinculo": "bolsa" if bolsa else "contrato",
            "area": "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": criado_em,
            "prazo": prazo,
            "link_oficial": achar_aviso(descricao, pagina),
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas


def ler_aviso(cliente, endereco):
    """Devolve (área, grau). Sem o aviso, ficam por confirmar, mas a vaga não se perde."""
    try:
        resposta = cliente.get(endereco)
        resposta.raise_for_status()
    except httpx.HTTPError as erro:
        print(f"AVISO: {FONTE}: aviso indisponível: {erro!r}"[:300], file=sys.stderr)
        return "a confirmar", "desconhecido"
    texto = ler_pdf(resposta.content)
    encontrada = AREA.search(texto)
    return encontrada[1] if encontrada else "a confirmar", achar_grau(texto)


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    vagas = []
    with cliente or criar_cliente() as cliente:
        for pagina, lista in LISTAS.items():
            resposta = cliente.get(ENDERECO.format(lista=lista))
            resposta.raise_for_status()
            vagas += ler_lista(resposta.json(), pagina, hoje)
            time.sleep(pausa)
        for vaga in vagas:
            if vaga["vinculo"] == "bolsa" and vaga["link_oficial"].endswith(".pdf"):
                vaga["area"], vaga["grau_exigido"] = ler_aviso(cliente, vaga["link_oficial"])
                time.sleep(pausa)
    return vagas
