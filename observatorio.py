"""Responde às perguntas do observatório com as consultas da pasta consultas/.

Para ver os números no terminal, a partir da pasta do projeto:
    python observatorio.py
Para o site, quem chama é o gerar_site.py.
"""

import sys
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

import banco

RAIZ = Path(__file__).parent
CONSULTAS = RAIZ / "consultas"

UNIVERSIDADES = "Universidades públicas"
POLITECNICOS = "Politécnicos"
CENTROS = "Centros e laboratórios"
PRIVADAS = "Privadas e fundações"
OUTRAS = "Outras"

# Os politécnicos passaram a chamar-se universidades. Para os comparar, vale a lista do
# Lote 4 do CLAUDE.md, com o nome novo e o antigo, e não o nome que usam hoje.
NOMES_DE_POLITECNICO = (
    "Universidade Politécnica", "Instituto Politécnico", "Politécnico",
    "Universidade de Leiria e Oeste", "Universidade Técnica do Porto")
NOMES_DE_CENTRO = (
    "INESC", "i3S", "Ipatimup", "GIMM", "LIP", "IPMA", "INIAV", "Instituto Nacional de Saúde",
    "Instituto Português do Mar", "Instituto Nacional de Investigação Agrária",
    "Laboratório Nacional", "Fundação Champalimaud")
NOMES_DE_PRIVADA = ("Universidade Católica", "Universidade Lusófona", "Fundação")


def tipo_de_instituicao(nome):
    nome = nome or ""
    # A FCT chama-se fundação, mas é pública e paga vagas em instituições de todos os tipos.
    if nome.startswith("Fundação para a Ciência"):
        return OUTRAS
    for tipo, nomes in ((POLITECNICOS, NOMES_DE_POLITECNICO), (CENTROS, NOMES_DE_CENTRO),
                        (PRIVADAS, NOMES_DE_PRIVADA)):
        if nome.startswith(nomes):
            return tipo
    return UNIVERSIDADES if nome.startswith(("Universidade", "Iscte", "ISCTE")) else OUTRAS


def trimestre_de(dia):
    """"2026-12-22" vira ("4.º trimestre de 2026", "2026-10-01", "2026-12-31")."""
    dia = date.fromisoformat(dia)
    numero = (dia.month - 1) // 3 + 1
    inicio = date(dia.year, 3 * numero - 2, 1)
    seguinte = date(dia.year + numero // 4, 3 * numero % 12 + 1, 1)
    return (f"{numero}.º trimestre de {dia.year}", inicio.isoformat(),
            (seguinte - timedelta(days=1)).isoformat())


def consultar(conexao, nome, inicio, fim, **outros):
    sql = (CONSULTAS / f"{nome}.sql").read_text(encoding="utf-8")
    return [dict(linha) for linha in conexao.execute(sql, {"inicio": inicio, "fim": fim, **outros})]


def comparar_com_anterior(conexao, inicio, fim, ultima_coleta):
    """Compara com o trimestre anterior, ou devolve None se ainda não é possível."""
    if ultima_coleta < fim:  # um trimestre a meio pareceria sempre uma queda
        return None
    vespera = date.fromisoformat(inicio) - timedelta(days=1)
    anterior, inicio_anterior, _ = trimestre_de(vespera.isoformat())
    linhas = consultar(conexao, "comparacao", inicio_anterior, fim, meio=inicio)
    if not linhas:
        return None
    return {"anterior": anterior, "fontes": linhas[0]["fontes"],
            "vinculos": [{c: linha[c] for c in ("vinculo", "antes", "depois")} for linha in linhas]}


def resumir(conexao, nome, inicio, fim, ultima_coleta):
    return {
        "nome": nome,
        "inicio": inicio,
        "fim": fim,
        "cobertura": consultar(conexao, "cobertura", inicio, fim)[0],
        "vinculos": consultar(conexao, "vinculos", inicio, fim),
        "areas": consultar(conexao, "areas", inicio, fim),
        "graus": consultar(conexao, "graus", inicio, fim),
        "instituicoes": consultar(conexao, "instituicoes", inicio, fim),
        "dias": consultar(conexao, "dias_para_concorrer", inicio, fim),
        "comparacao": comparar_com_anterior(conexao, inicio, fim, ultima_coleta),
    }


def montar_resumos(conexao):
    """Um resumo por trimestre em que apareceram vagas, do mais novo para o mais antigo."""
    conexao.create_function("tipo_de_instituicao", 1, tipo_de_instituicao, deterministic=True)
    dias = conexao.execute("SELECT DISTINCT primeira_vez_visto FROM observatorio").fetchall()
    trimestres = {trimestre_de(dia[0]) for dia in dias}
    ultima_coleta = conexao.execute("SELECT MAX(data) FROM coletas").fetchone()[0]
    return {
        "primeira_coleta": conexao.execute("SELECT MIN(data) FROM coletas").fetchone()[0],
        "ultima_coleta": ultima_coleta,
        "trimestres": [resumir(conexao, *trimestre, ultima_coleta)
                       for trimestre in sorted(trimestres, key=lambda t: t[1], reverse=True)],
    }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with closing(banco.abrir(RAIZ / "dados" / "observatorio.db")) as conexao:
        resumos = montar_resumos(conexao)
    for resumo in resumos["trimestres"]:
        print(f"\n{resumo['nome']}: {resumo['cobertura']}")
        for pergunta in ("vinculos", "areas", "graus", "instituicoes", "dias"):
            print(f"\n{pergunta}")
            for linha in resumo[pergunta]:
                print("  ", " | ".join(str(valor) for valor in linha.values()))
        print("\ncomparação com o trimestre anterior:", resumo["comparacao"] or "ainda não é possível")
