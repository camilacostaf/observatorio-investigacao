"""Coletor da Universidade Politécnica de Castelo Branco: docentes e bolsas."""

import re
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar, pagina_inesperada

ENDERECO = "https://www.ipcb.pt/conhecer/recursos-humanos/concursos/"
FONTE = "Universidade Politécnica de Castelo Branco"
ACEITA_ZERO = True  # os encerrados continuam na página e servem de conferência
# A categoria está no endereço: /concursos/docente/professor-adjunto-12/
VINCULOS = {"docente": "docência", "bolsa-de-investigacao": "bolsa", "investigador": "contrato"}
FORA = {"nao-docente"}

DATA = r"(\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2})"
PRAZO = re.compile(r"(?:Prazo para apresentação de candidaturas?|Data limite[^\d:]*)[.:]? ?" + DATA)
PUBLICACAO = re.compile(r"Data (?:de )?[Pp]ublicação: ?" + DATA)


def ler_dia(texto):
    return texto if "-" in texto else "-".join(reversed(texto.split("/")))


def ler_lista(html, hoje):
    vagas, com_prazo = [], 0
    for anuncio in BeautifulSoup(html, "html.parser").select("a.contest"):
        _, _, _, categoria, nome = anuncio["href"].strip("/").split("/")
        if categoria in FORA:
            continue
        if categoria not in VINCULOS:
            raise pagina_inesperada(FONTE, html)
        titulo, resumo = (limpar(p.text) for p in anuncio.select("p"))
        prazo, publicacao = PRAZO.search(resumo), PUBLICACAO.search(resumo)
        if not prazo:
            continue  # legislação e concursos antigos
        com_prazo += 1
        prazo = ler_dia(prazo[1])
        publicacao = ler_dia(publicacao[1]) if publicacao else ""
        if prazo < hoje or publicacao > hoje:
            continue
        projeto = re.search(r"projeto (.+?)(?:/| na Universidade|, (?:co-?)?financiado|, \(| Data)",
                            resumo, re.I)
        area = re.search(r"Área (?:disciplinar )?(?:de )+(.+)$", titulo)
        if VINCULOS[categoria] == "bolsa":
            titulo = re.sub(r" \((?:\d+|BI)\)$", "", titulo)
            titulo += f", projeto {projeto[1].strip()}" if projeto else ""
        codigo = re.search(r"OE\d{6}/\d{4}", resumo)
        vagas.append({
            # O nome no endereço pode ser reutilizado; a data de publicação distingue.
            "id": f"upcb-{nome}-{publicacao}".rstrip("-"),
            "titulo": f"{titulo} (Ref. {codigo[0]})" if codigo else titulo,
            "instituicao": FONTE,
            "unidade": "",
            "cidade": "",  # tem uma escola em Idanha-a-Nova
            "vinculo": VINCULOS[categoria],
            "area": area[1] if area else "a confirmar",
            "grau_exigido": "desconhecido",
            "data_abertura": publicacao,
            "prazo": prazo,
            "link_oficial": urljoin(ENDERECO, anuncio["href"]),
            "fonte": FONTE,
            "primeira_vez_visto": hoje,
            "ultima_vez_visto": hoje,
        })
    if not com_prazo:
        raise pagina_inesperada(FONTE, html)
    return vagas


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(ENDERECO)
        resposta.raise_for_status()
        return ler_lista(resposta.text, hoje)
