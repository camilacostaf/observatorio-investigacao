"""Banco de dados do observatório: guarda as vagas e nunca apaga nenhuma."""

import sqlite3

from coletores.comum import CAMPOS, validar

ESTRUTURA = """
CREATE TABLE IF NOT EXISTS fontes (
    nome       TEXT PRIMARY KEY,
    entrou_em  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS vagas (
    id                  TEXT PRIMARY KEY,
    titulo              TEXT NOT NULL,
    instituicao         TEXT,
    unidade             TEXT,
    cidade              TEXT,
    vinculo             TEXT NOT NULL,
    area                TEXT,
    grau_exigido        TEXT NOT NULL,
    data_abertura       TEXT,
    prazo               TEXT,
    link_oficial        TEXT NOT NULL,
    fonte               TEXT NOT NULL REFERENCES fontes (nome),
    primeira_vez_visto  TEXT NOT NULL,
    ultima_vez_visto    TEXT NOT NULL
);

-- Um registro por fonte e por dia. Sem isto, não daria para distinguir
-- "a vaga saiu do site" de "nesse dia a coleta falhou".
CREATE TABLE IF NOT EXISTS coletas (
    fonte  TEXT NOT NULL REFERENCES fontes (nome),
    data   TEXT NOT NULL,
    vagas  INTEGER NOT NULL,
    PRIMARY KEY (fonte, data)
);

-- A regra "nunca apagar" fica no próprio banco: vale até para um DELETE por engano.
CREATE TRIGGER IF NOT EXISTS nunca_apagar_vaga
BEFORE DELETE ON vagas
BEGIN
    SELECT RAISE(ABORT, 'Uma vaga nunca é apagada do banco.');
END;
"""

# Vaga nova é inserida. Vaga conhecida é atualizada, menos a data em que
# apareceu pela primeira vez. COALESCE mantém a data que já tínhamos se o site
# deixar de informá-la. O WHERE impede um arquivo antigo de desfazer um recente.
GUARDAR_VAGA = f"""
INSERT INTO vagas ({", ".join(CAMPOS)})
VALUES ({", ".join(":" + campo for campo in CAMPOS)})
ON CONFLICT (id) DO UPDATE SET
    titulo           = excluded.titulo,
    instituicao      = excluded.instituicao,
    unidade          = excluded.unidade,
    cidade           = excluded.cidade,
    vinculo          = excluded.vinculo,
    area             = excluded.area,
    grau_exigido     = excluded.grau_exigido,
    data_abertura    = COALESCE(excluded.data_abertura, vagas.data_abertura),
    prazo            = COALESCE(excluded.prazo, vagas.prazo),
    link_oficial     = excluded.link_oficial,
    ultima_vez_visto = excluded.ultima_vez_visto
WHERE excluded.ultima_vez_visto >= vagas.ultima_vez_visto
"""


def abrir(caminho):
    conexao = sqlite3.connect(caminho)
    conexao.row_factory = sqlite3.Row  # permite ler a coluna pelo nome
    conexao.execute("PRAGMA foreign_keys = ON")
    conexao.executescript(ESTRUTURA)
    return conexao


def contar(conexao):
    return conexao.execute("SELECT COUNT(*) FROM vagas").fetchone()[0]


def guardar(conexao, fonte, data, vagas, aceita_zero=False):
    """Guarda a coleta de uma fonte num dia. Devolve quantas vagas são novas."""
    if not vagas and not aceita_zero:
        raise ValueError(f"{fonte}: coleta vazia não é guardada.")
    for vaga in vagas:
        validar(vaga)

    antes = contar(conexao)
    # "with" faz tudo ou nada: se algo falhar no meio, o banco volta como estava.
    with conexao:
        conexao.execute(
            "INSERT INTO fontes VALUES (?, ?) ON CONFLICT DO NOTHING", (fonte, data))
        for vaga in vagas:
            # No banco, "não sabemos" é NULL, e não um texto vazio.
            conexao.execute(GUARDAR_VAGA, {c: v or None for c, v in vaga.items()})
        conexao.execute(
            "INSERT INTO coletas VALUES (?, ?, ?) "
            "ON CONFLICT DO UPDATE SET vagas = excluded.vagas",
            (fonte, data, len(vagas)))
    return contar(conexao) - antes
