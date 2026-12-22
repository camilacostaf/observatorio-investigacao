-- As vagas novas aumentaram ou diminuíram entre dois trimestres seguidos?
-- :inicio e :fim abrangem os dois; :meio é o primeiro dia do segundo.
WITH esperas AS (
    -- LAG olha para a linha anterior: dá os dias entre uma coleta e a seguinte
    SELECT fonte, data,
           julianday(data) - julianday(LAG(data) OVER (PARTITION BY fonte ORDER BY data)) AS dias
    FROM coletas
    WHERE data <= :fim
),
comparaveis AS (
    -- Entrou antes do início: as vagas que já estavam abertas nesse dia ficam fora
    -- do período. E nunca ficou mais de 7 dias sem coleta: a falha pareceria queda.
    SELECT nome
    FROM fontes
    JOIN esperas ON esperas.fonte = fontes.nome
    WHERE entrou_em < :inicio AND data >= :inicio
    GROUP BY nome
    HAVING MAX(dias) <= 7 AND julianday(:fim) - julianday(MAX(data)) <= 7
),
novas AS (
    -- A mesma vaga pode estar em duas fontes. Lemos também as cópias porque, se o site
    -- de uma universidade entrar a meio, o aviso do Diário passa a repetido dele, e
    -- a vaga sumiria da comparação. Vale a data em que a primeira fonte comparável a viu.
    SELECT COALESCE(c.repetida_de, c.vaga_id) AS id, MIN(v.primeira_vez_visto) AS vista_em
    FROM classificacao AS c
    JOIN vagas AS v ON v.id = c.vaga_id
    JOIN comparaveis ON comparaveis.nome = v.fonte
    GROUP BY 1
)
SELECT o.vinculo,
       SUM(vista_em < :meio)              AS antes,
       SUM(vista_em >= :meio)             AS depois,
       (SELECT COUNT(*) FROM comparaveis) AS fontes
FROM novas
JOIN observatorio AS o ON o.id = novas.id
WHERE vista_em BETWEEN :inicio AND :fim
GROUP BY o.vinculo;
