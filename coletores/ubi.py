"""Coletor da Universidade da Beira Interior: docentes e investigadores.

Tudo está numa só página, por isso o intervalo de 60 segundos que o robots.txt
pede entre pedidos não chega a ser necessário.
"""

import re
import time
from datetime import date
from urllib.parse import quote, urljoin

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada

ENDERECO = "https://www.ubi.pt/sites/academicos/pt/pagina/recrutamento"
FONTE = "Universidade da Beira Interior"
ACEITA_ZERO = True  # conferimos os títulos das tabelas antes de aceitar o zero

SITUACAO = re.compile(r"Candidaturas (a decorrer|encerradas)")
EDITAL = re.compile(r"Edital n\.?º ?(\d+(?:-[A-Z]{1,2})?)/(\d{4})")
DATA = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def em_portugues(texto):
    """"Auxiliar/Assistant" ou "Física - Gravitação / Physics - ...": fica o que vem antes."""
    return re.split(r"\s+/\s*|\s*/\s+|(?<=[a-z])/(?=(?:Assistant|Associate|Full|Principal))",
                    limpar(texto))[0].strip()


def ler_concursos(html, hoje):
    pagina = BeautifulSoup(html, "html.parser")
    # As tabelas de encerrados têm erros de escrita antigos e não nos servem.
    abertas = [tabela for tabela in pagina.select("table")
               if "decorrer" in (tabela.find_previous(string=SITUACAO) or "")]
    if not abertas:
        raise pagina_inesperada(FONTE, html)

    vagas = []
    for tabela in abertas:
        cabecalho, *linhas = tabela.select("tr")
        if "Data" not in cabecalho.text or "Edital" not in cabecalho.text:
            raise pagina_inesperada(FONTE, html)
        de_investigador = "Investigador" in cabecalho.text
        for linha in linhas:
            texto = limpar(linha.text)
            if not texto:
                continue  # sem concursos abertos, a tabela tem uma linha em branco
            edital, data = EDITAL.search(texto), DATA.findall(texto)
            if not edital or not data:
                raise ValueError(f"UBI: concurso em formato desconhecido: {texto[:80]!r}")
            dia, mes, ano = map(int, data[-1])
            prazo = date(ano, mes, dia).isoformat()
            if prazo < hoje:
                continue
            categoria, area = (em_portugues(c.text) for c in linha.select("td")[:2])
            numero, ano_do_edital = edital.groups()
            documento = linha.select_one("a[href*='/Ficheiros/']")
            vagas.append({
                "id": f"ubi-edital-{numero.lower()}-{ano_do_edital}",
                "titulo": f"{'Investigador' if de_investigador else 'Professor'} "
                          f"{categoria.lower()}: {area} (Ref. Edital n.º {numero}/{ano_do_edital})",
                "instituicao": "Universidade da Beira Interior",
                "unidade": "",
                "cidade": "Covilhã",
                "vinculo": "contrato" if de_investigador else "docência",
                "area": area,
                "grau_exigido": "desconhecido",
                "data_abertura": "",
                "prazo": prazo,
                "link_oficial": urljoin(ENDERECO, quote(documento["href"], safe="/:%"))
                                if documento else ENDERECO,
                "fonte": FONTE,
                "primeira_vez_visto": hoje,
                "ultima_vez_visto": hoje,
            })
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(ENDERECO)
        resposta.raise_for_status()
        time.sleep(pausa)
    return ler_concursos(resposta.text, hoje)
