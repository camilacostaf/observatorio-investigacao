"""Banco de dados do observatório: guarda as vagas e nunca apaga nenhuma."""

import sqlite3

from coletores.comum import CAMPOS, validar
from limpeza import achar_repetidas, descobrir_areas, descobrir_grau, fica_de_fora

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

-- As três tabelas seguintes são calculadas a partir de "vagas" e refeitas a cada
-- coleta. Se uma regra mudar, ela passa a valer também para as vagas antigas.
CREATE TABLE IF NOT EXISTS classificacao (
    vaga_id      TEXT PRIMARY KEY REFERENCES vagas (id),
    tecnica      INTEGER NOT NULL,            -- 1 = fora do observatório (ver fica_de_fora)
    repetida_de  TEXT REFERENCES vagas (id)   -- vazio = não é repetida
);

CREATE TABLE IF NOT EXISTS vaga_areas (
    vaga_id  TEXT NOT NULL REFERENCES vagas (id),
    area     TEXT NOT NULL,
    PRIMARY KEY (vaga_id, area)
);

-- O grau mínimo exigido, lido no anúncio ou descoberto no título.
CREATE TABLE IF NOT EXISTS vaga_graus (
    vaga_id  TEXT PRIMARY KEY REFERENCES vagas (id),
    grau     TEXT NOT NULL
);

-- O que o site e as análises devem ler: sem técnicas e sem repetidas.
CREATE VIEW IF NOT EXISTS observatorio AS
SELECT vagas.*
FROM vagas
JOIN classificacao ON classificacao.vaga_id = vagas.id
WHERE classificacao.tecnica = 0 AND classificacao.repetida_de IS NULL;

-- Um registro por fonte e por dia, com tudo o que a fonte mostrou. Sem isto, não daria para distinguir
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
# deixar de informá-la, e o CASE faz o mesmo com a área e o grau. O WHERE impede um arquivo antigo de desfazer um recente.
GUARDAR_VAGA = f"""
INSERT INTO vagas ({", ".join(CAMPOS)})
VALUES ({", ".join(":" + campo for campo in CAMPOS)})
ON CONFLICT (id) DO UPDATE SET
    titulo           = excluded.titulo,
    instituicao      = excluded.instituicao,
    unidade          = excluded.unidade,
    cidade           = excluded.cidade,
    vinculo          = excluded.vinculo,
    area             = CASE excluded.area WHEN 'a confirmar' THEN vagas.area
                                          ELSE excluded.area END,
    grau_exigido     = CASE excluded.grau_exigido WHEN 'desconhecido' THEN vagas.grau_exigido
                                                  ELSE excluded.grau_exigido END,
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
            if fica_de_fora(vaga):
                continue
            # No banco, "não sabemos" é NULL, e não um texto vazio.
            conexao.execute(GUARDAR_VAGA, {c: v or None for c, v in vaga.items()})
        conexao.execute(
            "INSERT INTO coletas VALUES (?, ?, ?) "
            "ON CONFLICT DO UPDATE SET vagas = excluded.vagas",
            (fonte, data, len(vagas)))
    return contar(conexao) - antes


def classificar(conexao):
    """Refaz a classificação de todas as vagas. Os dados originais não mudam."""
    vagas = conexao.execute("SELECT * FROM vagas").fetchall()
    repetidas = achar_repetidas(vagas)
    with conexao:
        conexao.execute("DELETE FROM classificacao")
        conexao.execute("DELETE FROM vaga_areas")
        conexao.execute("DELETE FROM vaga_graus")
        for vaga in vagas:
            conexao.execute(
                "INSERT INTO classificacao VALUES (?, ?, ?)",
                (vaga["id"], fica_de_fora(vaga), repetidas.get(vaga["id"])))
            conexao.executemany(
                "INSERT INTO vaga_areas VALUES (?, ?)",
                [(vaga["id"], area) for area in descobrir_areas(vaga["area"], vaga["titulo"])])
            conexao.execute(
                "INSERT INTO vaga_graus VALUES (?, ?)",
                (vaga["id"], descobrir_grau(vaga["grau_exigido"], vaga["titulo"])))
