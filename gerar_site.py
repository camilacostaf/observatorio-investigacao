"""Gera site/dados.json, o único arquivo que o site lê.

    python gerar_site.py

O banco guarda tudo; aqui saem só as vagas que ainda podem receber candidaturas.
O dia de hoje é conferido de novo no navegador de quem visita.
"""

import json
import re
import sys
from contextlib import closing
from pathlib import Path

import banco
import observatorio

RAIZ = Path(__file__).parent

# O que a página "Fontes" mostra. A chave é o nome da fonte no banco.
FONTES = {
    "Universidade do Porto (Apply)": {
        "nome": "Universidade do Porto",
        "link": "https://www.apply.up.pt/search?filters=public_status%3A%3D%3D%3Aopen",
        "cobre": "Todos os procedimentos com candidaturas abertas, com área e prazo.",
    },
    "Universidade de Coimbra (Apply)": {
        "nome": "Universidade de Coimbra",
        "link": "https://www.apply.uc.pt/search?filters=public_status%3A%3D%3D%3Aopen",
        "cobre": "Todos os procedimentos com candidaturas abertas, com área e prazo. "
                 "A lista não indica a faculdade.",
    },
    "Diário da República, 2.ª série": {
        "nome": "Diário da República, 2.ª série",
        "link": "https://diariodarepublica.pt/dr/home",
        "cobre": "Aberturas de concurso do ensino superior e da investigação publicadas "
                 "em cada dia. O prazo é calculado a partir dos dias úteis indicados no ato.",
    },
    "FCT": {
        "nome": "Fundação para a Ciência e a Tecnologia (FCT)",
        "link": "https://www.fct.pt/concursos/",
        "cobre": "Concursos abertos de bolsas e de emprego científico. "
                 "O financiamento de projetos fica de fora.",
    },
    "Iscte": {
        "nome": "Iscte",
        "link": "https://recrutamento.iscte-iul.pt/jobs",
        "cobre": "Docência, investigação e bolsas com candidaturas abertas no portal da "
                 "universidade.",
    },
    "Iscte Conhecimento e Inovação": {
        "nome": "Iscte Conhecimento e Inovação",
        "link": "https://recrutamento.conhecimentoinovacao.iscte-iul.pt/jobs",
        "cobre": "Contratos e bolsas dos centros de investigação do Iscte, como o CIES, o "
                 "DINÂMIA'CET, o CEI e o CIS.",
    },
    "IHC": {
        "nome": "Instituto de História Contemporânea (IHC)",
        "link": "https://ihc.fcsh.unl.pt/oportunidades/",
        "cobre": "Bolsas e contratos divulgados pelo instituto, na NOVA FCSH.",
    },
    "Universidade do Minho": {
        "nome": "Universidade do Minho",
        "link": "https://recrutamento.uminho.pt/portal-recrutamento/frontoffice/concursos.xhtml",
        "cobre": "Docentes e investigadores com candidaturas abertas. As bolsas ficam de fora, "
                 "porque cada centro publica as suas.",
    },
    "CECS": {
        "nome": "Centro de Estudos de Comunicação e Sociedade (CECS)",
        "link": "https://www.cecs.uminho.pt/",
        "cobre": "Bolsas e contratos anunciados nas notícias do centro, na Universidade do Minho.",
    },
    "Centro Algoritmi": {
        "nome": "Centro Algoritmi",
        "link": "https://algoritmi.uminho.pt/open-positions/",
        "cobre": "Bolsas e contratos do centro de engenharia e informática da Universidade do "
                 "Minho.",
    },
    "Lab2PT": {
        "nome": "Laboratório de Paisagens, Património e Território (Lab2PT)",
        "link": "https://lab2pt.net/opportunities",
        "cobre": "Bolsas e contratos do centro, na Universidade do Minho.",
    },
    "CBMA": {
        "nome": "Centro de Biologia Molecular e Ambiental (CBMA)",
        "link": "https://cbma.uminho.pt/opportunities/",
        "cobre": "Bolsas e contratos do centro, na Universidade do Minho. Os títulos estão em "
                 "inglês, como no original.",
    },
    "CIPsi": {
        "nome": "Centro de Investigação em Psicologia (CIPsi)",
        "link": "https://cipsi.uminho.pt/oportunidades",
        "cobre": "Bolsas e contratos do centro, na Universidade do Minho.",
    },
    "CES": {
        "nome": "Centro de Estudos Sociais (CES)",
        "link": "https://www.ces.uc.pt/pt/agenda-noticias/emprego-bolsas-estagios",
        "cobre": "Bolsas e contratos de investigação do centro, na Universidade de Coimbra.",
    },
    "ICS-ULisboa": {
        "nome": "Instituto de Ciências Sociais da Universidade de Lisboa (ICS)",
        "link": "https://www.ics.ulisboa.pt/info/concursos",
        "cobre": "Bolsas e contratos a termo. Os concursos de carreira vêm do portal da "
                 "Universidade de Lisboa e do Diário da República.",
    },
    "Universidade de Lisboa": {
        "nome": "Universidade de Lisboa",
        "link": "https://www.ulisboa.pt/info/recrutamento",
        "cobre": "Docentes, investigadores e bolseiros no portal da universidade. Algumas "
                 "faculdades e centros publicam bolsas só nos seus próprios sites.",
    },
    "Instituto Superior Técnico": {
        "nome": "Instituto Superior Técnico",
        "link": "https://drh.tecnico.ulisboa.pt/bolseiros/recrutamento/",
        "cobre": "Bolsas de investigação, na Universidade de Lisboa.",
    },
    "NOVA FCT": {
        "nome": "NOVA FCT, Faculdade de Ciências e Tecnologia",
        "link": "https://www.fct.unl.pt/recrutamento/concursos-abertos",
        "cobre": "Docentes e investigadores com candidaturas abertas. As outras faculdades da "
                 "NOVA ficam de fora.",
    },
    "UTAD, bolsas de investigação": {
        "nome": "Universidade de Trás-os-Montes e Alto Douro (UTAD)",
        "link": "https://www.campus.utad.pt/bolsasinvestigacao/lista",
        "cobre": "Bolsas de investigação com candidaturas abertas. Docentes e investigadores "
                 "ficam de fora.",
    },
    "Universidade da Beira Interior": {
        "nome": "Universidade da Beira Interior",
        "link": "https://www.ubi.pt/sites/academicos/pt/pagina/recrutamento",
        "cobre": "Docentes e investigadores com candidaturas abertas. As bolsas ficam de fora.",
    },
    "Universidade de Évora, bolsas": {
        "nome": "Universidade de Évora",
        "link": "https://www.uevora.pt/investigar/Oportunidades-de-Investigacao/concursos-bolsas-id",
        "cobre": "Bolsas de investigação com candidaturas abertas.",
    },
    "Universidade de Évora (docentes)": {
        "nome": "Universidade de Évora (docentes)",
        "link": "https://www.uevora.pt/universidade/organizacao/servicos/sadm/Concursos?folder=427",
        "cobre": "Concursos de professores. O edital diz quantos dias úteis dura o prazo, e a "
                 "data final é calculada por nós: confirme sempre no edital.",
    },
    "Universidade de Évora (investigadores)": {
        "nome": "Universidade de Évora (investigadores)",
        "link": "https://recrutamento.uevora.pt/processos-ativos",
        "cobre": "Concursos de investigadores com candidaturas abertas.",
    },
    "NOVA FCSH (Apply)": {
        "nome": "NOVA FCSH, Faculdade de Ciências Sociais e Humanas (docentes)",
        "link": "https://apply.fcsh.unl.pt/search?filters=public_status%3A%3D%3D%3Aopen",
        "cobre": "Concursos de docentes com candidaturas abertas, com área e prazo.",
    },
    "Universidade dos Açores": {
        "nome": "Universidade dos Açores",
        "link": "https://uac.pt/pt-pt/recrutamento",
        "cobre": "Docentes, investigadores e bolsas de investigação com candidaturas abertas.",
    },
    "Universidade Aberta (Apply)": {
        "nome": "Universidade Aberta",
        "link": "https://apply.uab.pt/search?filters=public_status%3A%3D%3D%3Aopen",
        "cobre": "Todos os procedimentos com candidaturas abertas, com área e prazo.",
    },
    "Universidade de Leiria e Oeste": {
        "nome": "Universidade de Leiria e Oeste (antigo Politécnico de Leiria)",
        "link": "https://recrutamento.ipleiria.pt/processos-ativos",
        "cobre": "Docentes, investigadores e bolsas de investigação com candidaturas abertas.",
    },
    "Universidade Politécnica de Lisboa": {
        "nome": "Universidade Politécnica de Lisboa",
        "link": "https://www.upl.pt/servicos/recursos-humanos/recrutamento/pessoal-docente",
        "cobre": "Docentes e bolsas de investigação. As vagas em que o site não indica o prazo "
                 "ficam de fora.",
    },
    "Universidade Politécnica de Coimbra": {
        "nome": "Universidade Politécnica de Coimbra",
        "link": "https://www.ipc.pt/sobre/rh/procedimentos-concursais/",
        "cobre": "Docentes, investigadores e bolsas de investigação com candidaturas abertas.",
    },
    "Universidade Politécnica de Bragança": {
        "nome": "Universidade Politécnica de Bragança",
        "link": "https://concursos.unipb.pt/ui/#/public/concursos/abertos",
        "cobre": "Docentes, investigadores e bolsas de investigação. Os docentes convidados "
                 "ficam de fora, porque têm um portal próprio.",
    },
    "Universidade Politécnica de Viana do Castelo": {
        "nome": "Universidade Politécnica de Viana do Castelo",
        "link": "https://www.ipvc.pt/ipvc/servicos/recursos-humanos/procedimentos-concursais/",
        "cobre": "Docentes, investigadores e bolsas de investigação. As vagas em que o site não "
                 "indica o prazo ficam de fora.",
    },
    "Universidade Politécnica de Setúbal": {
        "nome": "Universidade Politécnica de Setúbal",
        "link": "https://www.unips.pt/conhecer/organizacao/gestao-pessoas/recrutamento/"
                "candidaturas-abertas/",
        "cobre": "Docentes, investigadores e bolsas de investigação com candidaturas abertas.",
    },
    "Universidade Politécnica de Santarém": {
        "nome": "Universidade Politécnica de Santarém",
        "link": "https://www.unisantarem.pt/idi/bolsas-de-investigacao/",
        "cobre": "Só bolsas de investigação.",
    },
    "Universidade Politécnica de Castelo Branco": {
        "nome": "Universidade Politécnica de Castelo Branco",
        "link": "https://www.ipcb.pt/conhecer/recursos-humanos/concursos/",
        "cobre": "Docentes e bolsas de investigação com candidaturas abertas.",
    },
    "Universidade Politécnica da Guarda": {
        "nome": "Universidade Politécnica da Guarda",
        "link": "https://recrutamento.politecnicoguarda.pt/processos-ativos",
        "cobre": "Docentes, investigadores e bolsas de investigação com candidaturas abertas.",
    },
    "Universidade Politécnica do Cávado e do Ave": {
        "nome": "Universidade Politécnica do Cávado e do Ave",
        "link": "https://ipca.pt/procedimentos-concursais/",
        "cobre": "Docentes, investigadores e bolsas de investigação com candidaturas abertas.",
    },
    "INESC TEC": {
        "nome": "INESC TEC",
        "link": "https://www.inesctec.pt/pt/oportunidades/listagem",
        "cobre": "Bolsas e contratos de investigação.",
    },
    "INESC-ID": {
        "nome": "INESC-ID",
        "link": "https://www.inesc-id.pt/team/positions/",
        "cobre": "Bolsas e contratos de investigação.",
    },
    "i3S": {
        "nome": "i3S",
        "link": "https://www.i3s.up.pt/job-opportunities",
        "cobre": "Bolsas e contratos de investigação do i3S, IBMC, INEB e Ipatimup.",
    },
    "GIMM": {
        "nome": "GIMM",
        "link": "https://gimm.pt/jobs/?status=open",
        "cobre": "Bolsas e contratos de investigação. As vagas sem prazo na lista ficam de fora.",
    },
    "IEETA (Universidade de Aveiro)": {
        "nome": "IEETA (Universidade de Aveiro)",
        "link": "https://www.ieeta.pt/join-us/",
        "cobre": "Só bolsas de investigação.",
    },
    "LIP": {
        "nome": "LIP",
        "link": "https://www.lip.pt/?section=about&page=recruitment",
        "cobre": "Bolsas e contratos de investigação.",
    },
    "IPMA": {
        "nome": "IPMA",
        "link": "https://www.ipma.pt/pt/recrutamento/bolsas/",
        "cobre": "Bolsas e concursos para investigadores.",
    },
    "INIAV": {
        "nome": "INIAV",
        "link": "https://www.iniav.pt/bolsas-estagios",
        "cobre": "Bolsas e concursos para investigadores.",
    },
    "Ipatimup": {
        "nome": "Ipatimup",
        "link": "https://www.ipatimup.pt/emprego",
        "cobre": "Bolsas e contratos de investigação. Parte das vagas do instituto sai no i3S.",
    },
    "REM (ISEG)": {
        "nome": "REM, centros de Economia e Matemática do ISEG",
        "link": "https://rem.rc.iseg.ulisboa.pt/jobs/",
        "cobre": "Bolsas e contratos do consórcio, na Universidade de Lisboa.",
    },
    "JusGov": {
        "nome": "JusGov (Universidade do Minho)",
        "link": "https://www.jusgov.uminho.pt/centre/vacancies/",
        "cobre": "Bolsas do Centro de Investigação em Justiça e Governação.",
    },
    "ICVS": {
        "nome": "ICVS (Universidade do Minho)",
        "link": "https://icvs.uminho.pt/join-us/",
        "cobre": "Bolsas e contratos do Instituto de Investigação em Ciências da Vida e Saúde.",
    },
    "Fundação Champalimaud": {
        "nome": "Fundação Champalimaud",
        "link": "https://www.fchampalimaud.org/open-positions",
        "cobre": "Bolsas e contratos de investigação. Algumas vagas ficam abertas até serem "
                 "preenchidas, sem data-limite.",
    },
    "LNEC": {
        "nome": "LNEC",
        "link": "https://www.lnec.pt/careers/bic",
        "cobre": "Bolsas e concursos para investigadores do Laboratório Nacional de "
                 "Engenharia Civil.",
    },
    "NOVA IMS": {
        "nome": "NOVA IMS",
        "link": "https://novaims.unl.pt/pt/quem-somos/bolsa-de-emprego/",
        "cobre": "Docentes e investigadores da NOVA Information Management School.",
    },
    "Universidade Lusófona": {
        "nome": "Universidade Lusófona",
        "link": "https://www.ulusofona.pt/vagas",
        "cobre": "Docentes, investigadores e bolsas.",
    },
    "Católica, Instituto de Estudos Políticos": {
        "nome": "Católica, Instituto de Estudos Políticos",
        "link": "https://iep.lisboa.ucp.pt/pt-pt/concursos",
        "cobre": "Só este instituto. As outras faculdades da Católica ainda não estão cobertas.",
    },
    "Fundação Calouste Gulbenkian": {
        "nome": "Fundação Calouste Gulbenkian",
        "link": "https://gulbenkian.pt/bolsas-gulbenkian/",
        "cobre": "Só as bolsas para investigar em Portugal.",
    },
    "Fundação Oriente": {
        "nome": "Fundação Oriente",
        "link": "https://www.foriente.pt/a-fundacao/bolsas",
        "cobre": "Bolsas de doutoramento e de investigação.",
    },
    "ULisboa, Faculdade de Letras (bolsas)": {
        "nome": "ULisboa, Faculdade de Letras (bolsas)",
        "link": "https://www.letras.ulisboa.pt/pt/investigacao/investigar-em-le"
                "tras/bolsas-de-investigacao",
        "cobre": "Só bolsas. Docentes e investigadores vêm do portal central da ULisboa.",
    },
    "ULisboa, Instituto de Educação (bolsas)": {
        "nome": "ULisboa, Instituto de Educação (bolsas)",
        "link": "https://www.ie.ulisboa.pt/recrutamento",
        "cobre": "Só bolsas. Docentes e investigadores vêm do portal central da ULisboa.",
    },
    "ULisboa, Instituto de Geografia e Ordenamento do Território (bolsas)": {
        "nome": "ULisboa, Instituto de Geografia e Ordenamento do Território (bolsas)",
        "link": "https://www.igot.ulisboa.pt/recrutamento",
        "cobre": "Só bolsas. Docentes e investigadores vêm do portal central da ULisboa.",
    },
    "ULisboa, Faculdade de Medicina (bolsas)": {
        "nome": "ULisboa, Faculdade de Medicina (bolsas)",
        "link": "https://www.medicina.ulisboa.pt/fmul/organizacao/recrutamento/bolsas/",
        "cobre": "Só bolsas. Docentes e investigadores vêm do portal central da ULisboa.",
    },
    "ULisboa, Faculdade de Psicologia (bolsas)": {
        "nome": "ULisboa, Faculdade de Psicologia (bolsas)",
        "link": "https://www.psicologia.ulisboa.pt/sobre/rh/bolsas/",
        "cobre": "Só bolsas. Docentes e investigadores vêm do portal central da ULisboa.",
    },
    "ULisboa, Faculdade de Ciências (bolsas e contratos)": {
        "nome": "ULisboa, Faculdade de Ciências (bolsas e contratos)",
        "link": "https://concursus.ciencias.ulisboa.pt/concursos",
        "cobre": "Bolsas e contratos de doutorados da faculdade e da FCiências.ID. "
                 "Os docentes vêm do portal central da ULisboa.",
    },
    "Lisbon Public Law": {
        "nome": "Lisbon Public Law (Faculdade de Direito da ULisboa)",
        "link": "https://lisbonpubliclaw.pt/open-calls/",
        "cobre": "Bolsas e contratos de investigação em Direito Público.",
    },
    "ISEP (bolsas)": {
        "nome": "Instituto Superior de Engenharia do Porto (bolsas)",
        "link": "https://www.isep.ipp.pt/New/ViewNew/5672",
        "cobre": "Só bolsas de investigação. Os docentes não vêm desta página.",
    },
    "NOVA FCSH (bolsas)": {
        "nome": "NOVA FCSH, Faculdade de Ciências Sociais e Humanas (bolsas)",
        "link": "https://www.fcsh.unl.pt/faculdade/concursos_para_bolseiros/",
        "cobre": "Bolsas dos centros da faculdade, como o CICS.NOVA, o IPRI e o CESEM. "
                 "As do IHC vêm do site do instituto.",
    },
    "ESE do Porto (bolsas)": {
        "nome": "Escola Superior de Educação do Porto (bolsas)",
        "link": "https://www.ese.ipp.pt/anuncios/concursos/bolsas-de-investigacao-1/"
                "bolsas-de-investigacao",
        "cobre": "Só bolsas de investigação. O prazo e a área vêm do edital em PDF.",
    },
    "ESS do Porto (bolsas)": {
        "nome": "Escola Superior de Saúde do Porto (bolsas)",
        "link": "https://www.ess.ipp.pt/e2s/recrutamento/bolsas-de-investigacao/"
                "bolsas-de-investigacao",
        "cobre": "Só bolsas de investigação. O prazo e a área vêm do edital em PDF.",
    },
    "Universidade Politécnica de Beja (bolsas)": {
        "nome": "Universidade Politécnica de Beja (bolsas)",
        "link": "https://www.ipbeja.pt/servicos/srh/Paginas/"
                "ProcedimentosConcursaisBolseiros.aspx",
        "cobre": "Só bolsas de investigação. O prazo e a área vêm do edital em PDF.",
    },
    "Universidade Politécnica de Santarém (docentes)": {
        "nome": "Universidade Politécnica de Santarém (docentes)",
        "link": "https://recrutamento.ipsantarem.pt/processos-ativos",
        "cobre": "Docentes e investigadores. As bolsas vêm de outra página da universidade.",
    },
}

# O Diário mostra cada ato um dia só, então "saiu da lista" não quer dizer nada ali.
# Nas outras fontes, uma vaga que sumiu da lista já não recebe candidaturas.
SO_MOSTRA_O_DIA = "Diário da República, 2.ª série"

# Nestas fontes o ato diz quantos dias úteis dura o concurso, e a data é conta nossa. A
# universidade pode contar de outra forma, por isso o site mostra que é calculada.
PRAZO_CALCULADO = {SO_MOSTRA_O_DIA, "Universidade de Évora (docentes)", "NOVA IMS"}

VAGAS_ABERTAS = """
SELECT o.*, (SELECT json_group_array(area) FROM vaga_areas WHERE vaga_id = o.id) AS areas,
       g.grau
FROM observatorio AS o
JOIN vaga_graus AS g ON g.vaga_id = o.id
JOIN (SELECT fonte, MAX(data) AS data FROM coletas GROUP BY fonte) AS ultima
  ON ultima.fonte = o.fonte
WHERE (o.fonte = :so_mostra_o_dia OR o.ultima_vez_visto = ultima.data)
  -- sem prazo conhecido, mostramos por 30 dias depois da publicação
  AND (o.prazo >= :hoje OR (o.prazo IS NULL AND (
        o.fonte <> :so_mostra_o_dia OR o.data_abertura >= date(:hoje, '-30 days'))))
ORDER BY o.prazo IS NULL, o.prazo, o.titulo
"""

# Nomes curtos ou no plural que não se entendem fora do site de origem.
CATEGORIAS = {
    "Bolsas de Investigação": "Bolsa de investigação",
    "Auxiliar": "Investigador auxiliar",
    "Principal": "Investigador principal",
    "Coordenador": "Investigador coordenador",
}


def separar_titulo(titulo):
    """"IT137-26-537 - Bolsas de Investigação: Matemática" vira três partes."""
    final = re.fullmatch(r"(.+) \(Ref\. (.+)\)", titulo)  # como escrevemos no Iscte
    if final:
        return final.group(2), "", final.group(1)
    partes = re.match(r"([A-Z][A-Za-z0-9-]*\d) - ([^:]+?)(?:: (.+))?$", titulo)
    if not partes:
        return "", "", titulo
    referencia, categoria, assunto = partes.groups()
    categoria = CATEGORIAS.get(categoria, categoria)
    return referencia, categoria, (assunto or categoria).strip(" .,;")


def preparar(vaga):
    referencia, categoria, assunto = separar_titulo(vaga["titulo"])
    if not vaga["link_oficial"].startswith("https://"):
        raise ValueError(f"{vaga['id']}: link estranho: {vaga['link_oficial']}")
    return {
        "titulo": assunto,
        "categoria": categoria,
        "referencia": referencia,
        "instituicao": vaga["instituicao"] or "",
        "unidade": (vaga["unidade"] or "").removesuffix(f" da {vaga['instituicao']}"),
        "vinculo": vaga["vinculo"],
        "areas": json.loads(vaga["areas"]),
        "grau": vaga["grau"],
        "abertura": vaga["data_abertura"],
        "prazo": vaga["prazo"],
        "calculado": bool(vaga["prazo"]) and vaga["fonte"] in PRAZO_CALCULADO,
        "link": vaga["link_oficial"],
        "fonte": FONTES[vaga["fonte"]]["nome"],
    }


def montar_dados(conexao, hoje=None):
    ultima = conexao.execute("SELECT MAX(data) FROM coletas").fetchone()[0]
    vagas = conexao.execute(
        VAGAS_ABERTAS, {"hoje": hoje or ultima, "so_mostra_o_dia": SO_MOSTRA_O_DIA})
    fontes = conexao.execute("""
        SELECT nome, entrou_em, MAX(data) AS verificada_em
        FROM fontes JOIN coletas ON fonte = nome
        GROUP BY nome ORDER BY nome""").fetchall()
    vagas = [preparar(vaga) for vaga in vagas]
    return {
        "verificado_em": ultima,
        "vagas": vagas,
        "fontes": [
            FONTES[fonte["nome"]] | {
                "desde": fonte["entrou_em"],
                "verificada_em": fonte["verificada_em"],
                "lida": fonte["verificada_em"] == ultima,
                "vagas": sum(v["fonte"] == FONTES[fonte["nome"]]["nome"] for v in vagas),
            } for fonte in fontes],
    }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with closing(banco.abrir(RAIZ / "dados" / "observatorio.db")) as conexao:
        dados = montar_dados(conexao)
        numeros = observatorio.montar_resumos(conexao)
    destino = RAIZ / "site" / "dados.json"
    destino.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    print(f"{len(dados['vagas'])} vagas abertas de {len(dados['fontes'])} fontes em {destino.name}")
    destino = RAIZ / "site" / "numeros.json"
    destino.write_text(json.dumps(numeros, ensure_ascii=False), encoding="utf-8")
    print(f"{len(numeros['trimestres'])} trimestre(s) em {destino.name}")
