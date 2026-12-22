"""Coletor da Universidade Lusófona, que usa a mesma chamada que o navegador faz."""

import re
import time
from datetime import date

from coletores.comum import DE_INVESTIGACAO, PAUSA_SEGUNDOS, criar_cliente, limpar

ENDERECO = "https://www.ulusofona.pt/"
FONTE = "Universidade Lusófona"
ACEITA_ZERO = True  # muitos anúncios são só de pessoal administrativo

DOCENTES_E_INVESTIGADORES, BOLSEIROS_DE_DOUTORAMENTO = 5, 7
CIDADES = {1: "Lisboa", 2: "Porto", 3: "Portimão", 5: "Lisboa"}

BOLSA = re.compile(r"\bbols(?:a|eir)|fellowship|\bgrant", re.I)
DOCENTE = re.compile(r"professor|docente|leitor|assistente convidad", re.I)
AREA = re.compile(r"áreas? (?:disciplinar|científica)(?:es|s)? d[aeo]s? (.+?)"
                  r"(?: d[ao] (?:F\.?E|Faculdade|Escola|Universidade)|,|\.|$)")


def ler_resposta(resposta, hoje):
    """Devolve as vagas e o número de páginas."""
    dados = resposta.get("data") or {}
    if resposta.get("error") or not isinstance(dados.get("ads"), list) or "pages" not in dados:
        raise ValueError(f"{FONTE}: a resposta mudou de forma. Verificar o site.")
    vagas = []
    for anuncio in dados["ads"]:
        abertura, prazo = anuncio["ad_start_date"][:10], anuncio["ad_end_date"][:10]
        titulo, tipo = limpar(anuncio["ad_title"]), anuncio["type"]["ad_type_id"]
        if not abertura <= hoje <= prazo:
            continue
        # Concursos internos de promoção só aceitam quem já é da casa.
        if re.search(r"concurso interno", titulo + " " + (anuncio["ad_intro"] or ""), re.I):
            continue
        if BOLSA.search(titulo) or tipo == BOLSEIROS_DE_DOUTORAMENTO:
            vinculo = "bolsa"
        elif DOCENTE.search(titulo):
            vinculo = "docência"
        elif tipo == DOCENTES_E_INVESTIGADORES or DE_INVESTIGACAO.search(titulo):
            vinculo = "contrato"
        else:
            continue
        area = AREA.search(titulo)
        referencia = anuncio["ad_ref"]
        vagas.append({
            "id": "lusofona-" + referencia.replace("/", "-"),
            "titulo": f"{titulo} (Ref. {referencia})",
            "instituicao": FONTE,
            "unidade": "",
            "cidade": CIDADES.get((anuncio["ies"] or {}).get("ad_ies_id"), ""),
            "vinculo": vinculo,
            "area": area[1] if area else "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": abertura,
            "prazo": prazo,
            "link_oficial": f"{ENDERECO}vagas/{referencia.replace('/', '-')}",
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    return vagas, dados["pages"]


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    vagas, pagina, paginas = [], 1, 1
    with cliente or criar_cliente() as cliente:
        while pagina <= paginas:
            resposta = cliente.get(ENDERECO + "api/search/vagas", params={"page": pagina})
            resposta.raise_for_status()
            novas, paginas = ler_resposta(resposta.json(), hoje)
            vagas += novas
            pagina += 1
            time.sleep(pausa)
    return vagas
