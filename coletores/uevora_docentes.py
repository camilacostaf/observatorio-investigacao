"""Coletor dos concursos de docentes da Universidade de Évora.

A página é uma árvore de pastas: Pessoal docente > ano > concurso. Dentro de cada
concurso está o edital em PDF, que diz "30 dias úteis a contar da publicação". O prazo
é calculado a partir daí.
"""

import re
import sys
import time
from datetime import date, timedelta

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada
from coletores.editais import ler_pdf, somar_dias_uteis
from limpeza import AREA_NA_FRASE

ENDERECO = "https://www.uevora.pt/universidade/organizacao/servicos/sadm/Concursos"
PASTA_DOS_DOCENTES = 427
FONTE = "Universidade de Évora (docentes)"
ACEITA_ZERO = True  # as pastas antigas continuam lá e servem de conferência

# São cerca de 30 concursos por ano, com seis semanas de prazo. As oito pastas mais
# novas cobrem uns três meses.
MAXIMO_DE_PASTAS = 8
DIAS_PARA_LER = 75  # um edital mais velho já fechou: nem abrimos o PDF

EDITAL = re.compile(r"^(Edital|Aviso)\D*(\d+)[/_](\d{4})", re.I)
# Procurados sem espaços, porque o PDF pode separar os algarismos.
PUBLICACAO = re.compile(r"(\d{2})-(\d{2})-(\d{4})n\.?º\d+2\.?ªsérie", re.I)
DIAS_UTEIS = re.compile(r"prazode(\d+)(?:\(\w+\))?diasúteis,?acontardodiaimediato", re.I)
SUMARIO = re.compile(r"Sumário: ?(.+?)\.? Torna-se público", re.I)
NA_ESCOLA = re.compile(r",? d[ao] (?=Escola|Instituto)")  # "Enfermagem da Escola Superior..."
ESCOLA = re.compile(r"\b(?:Escola|Instituto) (?:de|Superior) .+$")


def ler_pastas(html):
    """Devolve {número: nome} das pastas que a página mostra."""
    pastas = {}
    for link in BeautifulSoup(html, "html.parser").select("li.tree-folder a[href*='folder=']"):
        pastas[int(link["href"].rsplit("=", 1)[1])] = limpar(link.text)
    return pastas


def escolher_anos(pastas, hoje):
    """Em janeiro ainda há concursos abertos na pasta do ano anterior."""
    ano = int(hoje[:4])
    return [numero for numero, nome in pastas.items() if nome in (str(ano), str(ano - 1))]


def achar_edital(html):
    """Devolve (referência, link, data em que foi posto no site), ou None."""
    for documento in BeautifulSoup(html, "html.parser").select(".documento_gesdoc"):
        link = documento.select_one(".nome a[href]")
        ato = link and EDITAL.search(limpar(link.text))
        if ato:
            return (f"{ato[1].capitalize()} n.º {ato[2]}/{ato[3]}", link["href"],
                    limpar(documento.select_one(".data-criacao").text))
    return None


def montar_vaga(referencia, link, texto, nome_da_pasta, hoje):
    """Devolve None se o prazo não se puder calcular ou se já tiver passado."""
    junto = re.sub(r"\s", "", texto)
    publicacao, dias = PUBLICACAO.search(junto), DIAS_UTEIS.search(junto)
    if not publicacao or not dias:
        print(f"AVISO: {FONTE}: edital sem prazo legível: {referencia}", file=sys.stderr)
        return None
    dia, mes, ano = publicacao.groups()
    abertura = f"{ano}-{mes}-{dia}"
    prazo = somar_dias_uteis(abertura, int(dias[1]))
    if not abertura <= hoje <= prazo:
        return None
    sumario = SUMARIO.search(texto)
    titulo = sumario[1] if sumario and len(sumario[1]) < 400 else nome_da_pasta
    area, escola = AREA_NA_FRASE.search(titulo), ESCOLA.search(titulo)
    return {
        "id": "uevora-" + re.sub(r"[^a-z0-9]+", "-", referencia.lower().replace("n.º ", "")),
        "titulo": f"{titulo} (Ref. {referencia})",
        "instituicao": "Universidade de Évora",
        "unidade": escola[0] if escola else "",
        "cidade": "Évora",
        "vinculo": "docência",
        "area": NA_ESCOLA.split(area[1])[0] if area else "a confirmar",
        "grau_exigido": "desconhecido",
        "data_abertura": abertura,
        "prazo": prazo,
        "link_oficial": link,
        "fonte": FONTE,
        "primeira_vez_visto": hoje,
        "ultima_vez_visto": hoje,
    }


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    limite = (date.fromisoformat(hoje) - timedelta(days=DIAS_PARA_LER)).isoformat()
    vagas = []
    with cliente or criar_cliente() as cliente:
        def baixar(endereco):
            resposta = cliente.get(endereco)
            resposta.raise_for_status()
            time.sleep(pausa)
            return resposta

        def abrir(pasta):
            return baixar(f"{ENDERECO}?folder={pasta}").text

        raiz = abrir(PASTA_DOS_DOCENTES)
        anos = escolher_anos(ler_pastas(raiz), hoje)
        if not anos:
            raise pagina_inesperada(FONTE, raiz)
        concursos = {}
        for pasta_do_ano in anos:
            concursos |= {numero: nome for numero, nome in ler_pastas(abrir(pasta_do_ano)).items()
                          if re.match(r"conc", nome, re.I)}
        if not concursos:
            raise pagina_inesperada(FONTE, raiz)
        # O número da pasta cresce com o tempo: os maiores são os mais novos.
        for numero in sorted(concursos, reverse=True)[:MAXIMO_DE_PASTAS]:
            edital = achar_edital(abrir(numero))
            if not edital:
                print(f"AVISO: {FONTE}: pasta sem edital: {concursos[numero][:100]}",
                      file=sys.stderr)
                continue
            referencia, link, posto_no_site = edital
            if posto_no_site < limite:
                continue
            vaga = montar_vaga(referencia, link, ler_pdf(baixar(link).content),
                               concursos[numero], hoje)
            if vaga:
                vagas.append(vaga)
    return vagas
