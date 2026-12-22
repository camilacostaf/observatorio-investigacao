"""Coletor do Diário da República, 2.ª série (RSS).

O RSS traz só os atos da edição do dia, de todo o Estado. Ficamos com os que
abrem concursos ou bolsas no ensino superior e na investigação.
"""

import re
import time
import xml.etree.ElementTree as ET
from datetime import date

from coletores.comum import PAUSA_SEGUNDOS, criar_cliente, limpar

ENDERECO = "https://files.diariodarepublica.pt/rss/serie2-html.xml"
FONTE = "Diário da República, 2.ª série"
ACEITA_ZERO = True  # há dias sem nenhum concurso da nossa área

ATOS = re.compile(r"^(Aviso|Edital|Despacho)\b")

ENSINO_E_CIENCIA = re.compile(
    r"universidade|polit[ée]cnic|instituto superior|escola superior|faculdade"
    r"|laborat[óo]rio nacional|instituto nacional de (saúde|investigação)"
    r"|instituto português do mar|fundação para a ciência"
    r"|bolsas? de (investigação|iniciação)|investigação científica"
    r"|investigador\w* (doutorad|auxiliar|principa|coordenador|científic)", re.I)

# Também marca onde acaba o nome da entidade e começa o assunto, porque o
# Diário escreve os dois seguidos, sem separador.
INICIO_DO_ASSUNTO = re.compile(
    r"(?<=\s)(Abertura|Abre|Encontra-se|Torna|Faz|Publica|Publicação|Concurso|Concursos"
    r"|Procedimento|Procedimentos|Recrutamento|Recruta|Contratação|Bolsas?|Oferta|Edital"
    r"|Aviso|Anúncio|Seleção|Constituição|Atribuição)\b")

ABRE_VAGA = re.compile(r"concurs|recrutamento|bolsas? de (investigação|iniciação)", re.I)

# Atos sobre concursos que já passaram, ou que não abrem vaga de trabalho.
NAO_ABRE_VAGA = re.compile(
    r"homologa|lista (unitária|definitiva|nominativa|de |final)|ordenação final|cessação"
    r"|retifica|celebra|delegação de competências|\banula|revoga|na sequência d"
    r"|(projeto de|publica o|aprova o|alteração (ao|do)) regulamento"
    r"|(alteração|substituição|composição) do júri|deserto|concurso especial"
    r"|fixação de vagas|conclusão|período experimental|concurso público|mobilidade", re.I)

# Os títulos aparecem com maiúscula ou minúscula, mas o nome, sempre com maiúscula.
NOME_DE_PESSOA = re.compile(
    r"\b([Dd]outora?|[Mm]estre|[Ll]icenciad[oa]|[Pp]rof\.|[Tt]rabalhadora?)"
    r"\s+[A-ZÁÉÍÓÚÂÊÔ]")

VINCULOS = [  # a ordem importa: vale o primeiro que aparecer
    ("bolsa", re.compile(r"bolsas? de (investigação|iniciação)|bolseir", re.I)),
    ("docência", re.compile(r"professor|docente|leitor", re.I)),
    ("contrato", re.compile(r"investigador|assistente\w* de investigação"
                            r"|carreira de investigação", re.I)),
    ("outro", re.compile(r"técnic[oa]|assistente operacional|dirigente|direção"
                         r"|dirigido|administrador", re.I)),
]

# O Diário escreve "Nova", e a universidade, "NOVA". Seriam duas nas contagens.
NOMES = {"universidade nova de lisboa": "Universidade NOVA de Lisboa"}


def separar(descricao):
    """Divide "Universidade X - Faculdade Y Abertura de..." nas suas partes."""
    corte = INICIO_DO_ASSUNTO.search(descricao)
    if corte is None:
        return "", "", descricao  # sem certeza, não inventamos a instituição
    entidade = descricao[:corte.start()].strip()
    instituicao, _, unidade = entidade.partition(" - ")
    instituicao = NOMES.get(instituicao.lower(), instituicao)
    return instituicao, unidade, descricao[corte.start():]


def interessa(ato, descricao):
    _, _, assunto = separar(descricao)
    return bool(
        ATOS.search(ato)
        and ENSINO_E_CIENCIA.search(descricao)
        and ABRE_VAGA.search(assunto)
        and not NAO_ABRE_VAGA.search(assunto)
        and not NOME_DE_PESSOA.search(descricao))


def converter(descricao, link, publicado_em, hoje):
    instituicao, unidade, assunto = separar(descricao)
    vinculo = next(
        (nome for nome, padrao in VINCULOS if padrao.search(assunto)), "a confirmar")
    return {
        "id": "dr-" + "-".join(link.rstrip("/").split("/")[-2:]),
        "titulo": assunto,
        "instituicao": instituicao,
        "unidade": unidade,
        "cidade": "",
        "vinculo": vinculo,
        "area": "a confirmar",
        "grau_exigido": "desconhecido",
        "data_abertura": publicado_em,  # o prazo conta a partir da publicação
        "prazo": "",  # o RSS não informa
        "link_oficial": link,
        "fonte": FONTE,
        "primeira_vez_visto": hoje,
        "ultima_vez_visto": hoje,
    }


def ler_rss(conteudo, hoje):
    canal = ET.fromstring(conteudo).find("channel")
    atos = canal.findall("item") if canal is not None else []
    if not atos:
        # Uma edição sem nenhum ato não existe: é sinal de problema.
        raise ValueError("Diário da República: o RSS veio sem atos.")
    data = re.search(r"\d{4}-\d{2}-\d{2}", canal.findtext("description") or "")
    if data is None:
        raise ValueError("Diário da República: o RSS veio sem a data da edição.")

    vagas = {}
    for ato in atos:
        descricao = limpar(ato.findtext("description"))
        if interessa(limpar(ato.findtext("title")), descricao):
            vaga = converter(descricao, limpar(ato.findtext("link")), data.group(), hoje)
            vagas[vaga["id"]] = vaga
    return list(vagas.values())


def coletar(hoje=None, cliente=None, pausa=PAUSA_SEGUNDOS):
    hoje = hoje or date.today().isoformat()
    with cliente or criar_cliente() as cliente:
        resposta = cliente.get(ENDERECO)
        resposta.raise_for_status()
    time.sleep(pausa)
    return ler_rss(resposta.content, hoje)
