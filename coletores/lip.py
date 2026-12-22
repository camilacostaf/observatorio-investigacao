"""Coletor do LIP (física de partículas): bolsas e investigadores.

A página traz todos os concursos desde sempre em JSON, dentro do próprio HTML. Alguns
têm nomes de júri e orientadores: só lemos os campos de que precisamos.
"""

import json
import re
from datetime import date

from bs4 import BeautifulSoup

from coletores.comum import (
    DE_INVESTIGACAO, PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada)

ENDERECO = "https://www.lip.pt/?section=about&page=recruitment"
FONTE = "LIP"
ACEITA_ZERO = True  # os encerrados continuam na página e servem de conferência
CONCURSO = 1  # o tipo 2 são temas de tese, e a outra lista é de outras instituições

BOLSA = re.compile(r"bolsa|fellowship|grant", re.I)
# O LIP também tem bolsas de informática e de ciências sociais computacionais. Por isso
# não assumimos Física: a área só entra quando o anúncio a diz.
AREA = re.compile(r"(?:área científica|investigação científica na área) d[aeo] "
                  r"(.+?)(?:,? com |,? aplicad|\.|$)")


def ler_lista(html, hoje):
    inicio = html.find('[{"id_rhumanos"')
    if inicio < 0:
        raise pagina_inesperada(FONTE, html)
    # raw_decode lê o JSON e para no fim dele, sem se importar com o resto da página
    concursos, _ = json.JSONDecoder().raw_decode(html[inicio:])
    concursos = [c for c in concursos if c["tipo"] == CONCURSO]
    if not concursos:
        raise pagina_inesperada(FONTE, html)
    vagas = []
    for concurso in concursos:
        abertura, prazo = concurso["data_ini"], concurso["data_fim"]
        titulo = limpar(concurso["titulo_pt"] or concurso["titulo_en"])
        bolsa = bool(BOLSA.search(titulo))
        if not abertura <= hoje <= prazo or not (bolsa or DE_INVESTIGACAO.search(titulo)):
            continue
        titulo = re.sub(r"^[A-ZÀ-Ú() ]{8,}(?= |$)", lambda m: m[0].capitalize(), titulo)
        descricao = BeautifulSoup(concurso["desc_pt"] or "", "html.parser").get_text(" ")
        area = AREA.search(limpar(descricao))
        vagas.append({
            "id": f"lip-{concurso['id_rhumanos']}",
            "titulo": titulo,
            "instituicao": FONTE,
            "unidade": "",
            "cidade": "",  # tem polos em Lisboa, Coimbra e Braga
            "vinculo": "bolsa" if bolsa else "contrato",
            "area": area[1] if area else "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": ENDERECO + "&filter=opencalls#opencalls",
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
        return ler_lista(resposta.text, hoje)
