"""Regras de classificação: áreas científicas, vagas técnicas e repetidas.

As áreas são as 6 grandes áreas da OCDE (classificação FOS). Uma vaga pode ter
várias: fica com todas as que aceita.
"""

import re
import unicodedata
from datetime import date

A_CONFIRMAR = "a confirmar"
EXATAS = "Ciências exatas e naturais"
ENGENHARIA = "Engenharia e tecnologia"
SAUDE = "Ciências médicas e da saúde"
AGRARIAS = "Ciências agrárias e veterinárias"
SOCIAIS = "Ciências sociais"
HUMANIDADES = "Humanidades e artes"

# A ordem importa: cada expressão encontrada é retirada do texto antes de se
# procurar a seguinte. Assim, "Engenharia Química" não conta também como Química.
# As expressões estão sem acentos e em minúsculas, como o texto que comparamos.
REGRAS = [
    ({AGRARIAS}, r"engenharia (agronomica|florestal|zootecnica|agricola)|medicina veterinaria"
                 r"|agronom\w*|agricol\w*|agricultura|agrari\w*|florest\w*|veterinari\w*"
                 r"|ciencias? animal|zootecnia|ciencias? do solo|pescas?|aquicultura"
                 r"|producao aquatica|producao animal\W*(nutricao)?"),
    ({SOCIAIS, EXATAS}, r"antropologia biologica"),
    ({EXATAS}, r"geografia fisica|climatologia|meteorologia"),
    ({ENGENHARIA}, r"gestao industrial|(engenharias?|enga|engo|eng\.)( (do|da|de|dos|e))?( \w+)?"
                   r"|(\w+ )?engineering|(bio|neuro)engenharia|bioengineering|biotecnolog\w*"
                   r"|tecnologias industriais|ele(c)?trotecni\w*"
                   r"|biotechnology|robotica|nanotecnolog\w*|telecomunicac\w*|energias?|vibracoes mecanicas"
                   r"|aeroespacia(l|is)|eletronica|biomateria(l|is)|transportes|recursos hidricos|hidraulica"
                   r"|barragens|geotecni\w*"),
    ({SOCIAIS, HUMANIDADES}, r"ciencias sociais e humanas"),
    ({HUMANIDADES}, r"ciencias da linguagem|humanidades|historia|arqueolog\w*|filosof\w*|literatur\w*|linguist\w*"
                    r"|linguas|letras|artes?|arquite(c)?tura|design|desenho|pintura|escultura"
                    r"|musica|teatro|cinema|danca|patrimonios?|museolog\w*|traducao|teologia"
                    r"|religi\w*|etica|poetica|hermeneutica"
                    r"|estudos (classicos|literarios|artisticos|culturais|medievais|alemaes"
                    r"|ingleses|norte-americanos|anglo\w*|germanicos|romanicos|franceses|espanhois|portugueses"
                    r"|asiaticos|africanos)"),
    ({SAUDE}, r"medicina|medicas?|saude|enfermagem|farmac\w*|biomedic\w*|neuroci\w*|neuroimuno\w*"
              r"|analises clinicas|diagnostico e terapeutica"
              r"|neuroimag\w*|neuropsico\w*|doencas?|clinicas?|nutricao|fisioterapia"
              r"|epidemiolog\w*|imunolog\w*|oncolog\w*|desporto|educacao fisica"
              r"|medicine|health sciences?|immunology|neurosciences?|neurology"),
    ({SOCIAIS}, r"ciencias sociais|sociolog\w*|antropolog\w*|psicolog\w*|economi\w*|gestao"
                r"|direito|ciencias (juridicas|criminais)|educacao|ciencias? politicas?|politicas publicas|jornalismo"
                r"|comunicacao|ciencias? da informacao|ciencias documentais|geografia|demografia|criminologia"
                r"|relacoes internacionais|servico social|turismo|contabilidade|marketing"
                r"|communication sciences?|estudos (de genero|urbanos|europeus)"),
    ({EXATAS}, r"ciencias (exatas|naturais|biologicas|da terra)|matematica\w*|estatistica"
               r"|fisica|astro\w*|cosmolog\w*|quimica|bioquimica|biologia|microbiologia|ecologia|genetica"
               r"|geologia|geociencias|oceanografia|ciencias do ambiente|ciencias? ambienta(l|is)|computacao"
               r"|computadores|ciencias? (de|dos) dados|intelige ?ncia artificial|informatica"
               r"|programacao|software|exact sciences|sistemas (computacionais|inteligentes)|sistemas de informacao|tecnologias de informacao|biological sciences"
               r"|biology|microbiology|ecology|genetics|chemistry|biochemistry|physics"
               r"|mathematics|environmental sciences?|computer science|informatics"
               r"|physical sciences|geology|geophysics|oceanography"),
]
REGRAS = [(areas, re.compile(rf"\b({padrao})\b")) for areas, padrao in REGRAS]

# No Diário da República a área vem no meio da frase. Só confiamos quando ela é
# anunciada, para "Faculdade de Medicina" não virar área de um contabilista.
AREA_NA_FRASE = re.compile(
    r"\báreas? (?:(?:disciplinar(?:es)?|científicas?) )?(?:de|da|do|em) (.+?)"
    r"(?:, (?:da|do|na|no|em regime|com ênfase)\b| do Departamento\b|\.| \(Ref\.|;|$)", re.I)

# CTTI-PI-49/26-ISISE(1) no Diário, CTTI-PI-49-26-ISISE(1) noutros lugares
DE_CARREIRA = re.compile(r"indeterminado|carreira|auxiliar|principal|coordenador|promoção", re.I)
CONTRATO_DO_MINHO = re.compile(r"\bCTT?I-[A-Z]+-\d+[-/]\d+-\w+\(\d+\)")

# (Ref. Edital n.º 1220/2026) ou (Ref. Aviso n.º 25721/2025/2)
ATO_DO_DIARIO = re.compile(r"\(Ref\. (Edital|Aviso)[^\d)]*(\d+)/(\d{4})(?:/2)?\)$", re.I)
USAM_NUMERO_DO_DIARIO = {"Iscte", "Universidade de Lisboa", "Universidade da Beira Interior",
                         "NOVA FCT", "Universidade dos Açores", "Universidade de Évora (docentes)",
                         "Universidade Politécnica de Coimbra",
                         "Universidade Politécnica de Bragança",
                         "Universidade Politécnica de Viana do Castelo",
                         "Universidade Politécnica do Cávado e do Ave", "IPMA", "INIAV",
                         "Instituto Nacional de Saúde Doutor Ricardo Jorge", "LNEC", "NOVA IMS"}

TECNICA = re.compile(
    r"técnic[oa]\b|pessoal teg|assistente operacional|dirigente|direção|dirigido"
    r"|administrador", re.I)

# Uma promoção interna só aceita quem já é da casa, e uma bolsa que só paga a propina não é
# um lugar de investigação. "Concurso" tem de estar escrito, para não apanhar "Medicina Interna".
SEM_LUGAR_ABERTO = re.compile(
    r"\bconcurs(o|os|al|ais) (documenta(l|is) )?intern[oa]s?\b|\bintern[oa]s? (de|para) (promoc|progress)"
    r"|\bbolsas?( de estudo)? (para |de )?(o )?pagamento d[aeo]s? propinas?\b")


def simplificar(texto):
    """Tira acentos e maiúsculas, para "Eletrotécnica" e "eletrotecnica" serem iguais."""
    sem_acentos = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in sem_acentos if not unicodedata.combining(c)).lower()


# O grau é o mínimo que a pessoa já tem de ter. A ordem importa: se a vaga aceita
# licenciados e mestres, fica "licenciatura". As expressões estão sem acentos.
# Nos professores universitários e nos investigadores, o doutoramento é exigido por lei
# (artigos 40.º a 41.º-A do Estatuto da Carreira Docente Universitária, artigo 10.º do
# Estatuto da Carreira de Investigação, Lei 55/2025, e Decreto-Lei 57/2016). Nos
# politécnicos, só no professor coordenador principal: para adjunto e coordenador, o
# título de especialista também serve.
# "Estudante" fica no fim de propósito: é para bolsas de iniciação ou de quem está a tirar
# um curso, quando o título não diz que grau a pessoa já tem de ter.
GRAUS = [
    ("licenciatura", r"para (o |a |estudantes? )?licenciad[oa]s?\b|\(licenciad[oa]\)|\(bsc\)"
                     r"|\bbil/| - lic - "),
    ("mestrado", r"para (o |a )?mestres?\b|doutoramento ou mestres?\b|: mestres? na area|\(mestre\)"
                 r"|\(msc\)|fellowship msc|\bbim/"),
    ("doutoramento", r"\b(investigador\S*|contratad[oa]|para) doutorad[oa]s?\b|\bnivel inicial\b"
                     r"|\bpos-?dout|\bpost-?doc|\bbipd\b"
                     r"|\binvestigador\S*[ -](auxiliar|principal|coordenador)"
                     r"|\bprofessor\S* coordenador\S* principa(l|is)\b"
                     r"|^it074\S* - (auxiliar|principal|coordenador)\b"
                     r"|\bprofessor\S* (auxiliar(es)?|associad\S*|catedratic\S*)(?! convidad)"),
    ("estudante", r"\biniciacao (a |na |em )?investigacao|\bbii\b|\bdoutorand[oa]s?\b|\bmestrand[oa]s?\b"
                  r"|\bestudantes? de (licenciatura|mestrado|doutoramento)\b"
                  r"|\bbolsas? de doutoramento\b|\bbolsas? de investigacao para doutoramento\b"
                  r"|\bphd student"),
]
GRAUS = [(grau, re.compile(padrao)) for grau, padrao in GRAUS]


def descobrir_grau(grau, titulo):
    """O que o anúncio diz vale mais; sem isso, procura no título."""
    if grau != "desconhecido":
        return grau
    texto = simplificar(titulo)
    return next((nome for nome, padrao in GRAUS if padrao.search(texto)), "desconhecido")


def descobrir_areas(area, titulo):
    """Devolve todas as áreas citadas, ou "a confirmar" se nenhuma for reconhecida."""
    if not area or area == A_CONFIRMAR:
        encontrada = AREA_NA_FRASE.search(titulo)
        area = encontrada.group(1) if encontrada else ""
    texto = simplificar(area)
    areas = set()
    for grupo, padrao in REGRAS:
        texto, vezes = padrao.subn(" | ", texto)
        if vezes:
            areas |= grupo
    return sorted(areas) or [A_CONFIRMAR]


def e_tecnica(vaga):
    """Vagas técnicas e administrativas não fazem parte do observatório."""
    return vaga["vinculo"] == "outro" and bool(TECNICA.search(vaga["titulo"]))


def fica_de_fora(vaga):
    """O que o observatório não conta, venha de que fonte vier."""
    return e_tecnica(vaga) or bool(SEM_LUGAR_ABERTO.search(simplificar(vaga["titulo"])))


def so_letras_e_numeros(texto):
    """"CTTI-PI-49/26-ISISE(1)" e "CTTI-PI-49-26-ISISE(1)" ficam iguais."""
    return re.sub(r"[^a-z0-9]", "", simplificar(texto))


def juntar_contratos_do_ics(vagas):
    """Os contratos a termo do ICS-ULisboa saem no site do instituto e no Diário.

    O site não diz o número do ato. Ligamos cada ato a um contrato que surgiu na mesma
    quinzena, um para um: o par pode trocar entre vagas gémeas, mas a contagem fica certa.
    """
    def dia(vaga):
        return date.fromisoformat(vaga["primeira_vez_visto"])

    livres = [v for v in vagas if v["fonte"] == "ICS-ULisboa" and v["vinculo"] == "contrato"]
    repetidas = {}
    for ato in vagas:
        if not (ato["id"].startswith("dr-")
                and ato["instituicao"] == "Universidade de Lisboa"
                and ato["vinculo"] == "contrato"
                and "Instituto de Ciências Sociais" in (ato["unidade"] or "")
                and not DE_CARREIRA.search(ato["titulo"])):
            continue
        par = next((v for v in livres if abs((dia(v) - dia(ato)).days) <= 15), None)
        if par:
            livres.remove(par)
            repetidas[ato["id"]] = par["id"]
    return repetidas


def achar_repetidas(vagas):
    """Liga cada ato do Diário da República à mesma vaga no site da universidade.

    A pista é a referência (ex.: IT160-26-46), que aparece nos dois lugares. No
    Iscte, em Lisboa e na Beira Interior, ela é o próprio número do ato no Diário
    (ex.: Edital n.º 1220/2026).
    Devolve {id da repetida: id da principal}. A principal é a da universidade,
    que informa mais: área e prazo.
    """
    por_referencia = {
        (v["instituicao"], v["titulo"].split(" - ")[0]): v["id"]
        for v in vagas if "(Apply)" in v["fonte"]}
    por_ato = {}
    for v in vagas:
        ato = ATO_DO_DIARIO.search(v["titulo"])
        if ato and v["fonte"] in USAM_NUMERO_DO_DIARIO:
            por_ato[(ato.group(1).lower(), ato.group(2), ato.group(3))] = v["id"]
    repetidas = juntar_contratos_do_ics(vagas)
    # O mesmo contrato do Minho pode sair no portal, no site do centro e no Diário.
    # A referência é igual, só a pontuação muda. Fica o que informa mais.
    por_contrato = {}
    for v in vagas:
        contrato = CONTRATO_DO_MINHO.search(v["titulo"])
        if contrato and v["instituicao"] == "Universidade do Minho":
            por_contrato.setdefault(so_letras_e_numeros(contrato.group()), []).append(v["id"])
    for ids in por_contrato.values():
        ids.sort(key=lambda i: (i.startswith("dr-"), not i.startswith("minho-"), i))
        repetidas.update({outra: ids[0] for outra in ids[1:]})
    for vaga in vagas:
        if not vaga["id"].startswith("dr-"):
            continue
        # dr-edital-1220-2026-1207007423 ou dr-aviso-extrato-31326-2026-1207007432
        ato = re.match(r"dr-(\w+?)-\D*(\d+)-(\d+)", vaga["id"])
        principal = por_ato.get(ato.groups()) if ato else None
        if principal:
            repetidas[vaga["id"]] = principal
        for referencia in re.findall(r"[A-Z][A-Z0-9]*(?:-[A-Z]+)*-\d+-\d+", vaga["titulo"]):
            principal = por_referencia.get((vaga["instituicao"], referencia))
            if principal:
                repetidas[vaga["id"]] = principal
    return repetidas
