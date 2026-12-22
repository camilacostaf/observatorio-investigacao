-- Quantos dias há para concorrer?
-- Usamos a mediana: um concurso de 60 dias não a desloca, como faria com a média.
-- O SQLite não tem MEDIAN, então ordenamos as vagas e ficamos com a do meio.
WITH duracoes AS (
    SELECT vinculo, julianday(prazo) - julianday(data_abertura) AS dias
    FROM observatorio
    WHERE primeira_vez_visto BETWEEN :inicio AND :fim
      AND prazo IS NOT NULL AND data_abertura IS NOT NULL
),
em_ordem AS (
    SELECT vinculo, dias,
           ROW_NUMBER() OVER (PARTITION BY vinculo ORDER BY dias) AS posicao,
           COUNT(*) OVER (PARTITION BY vinculo) AS vagas
    FROM duracoes
)
SELECT vinculo, vagas,
       -- com número par de vagas há duas no meio, e a mediana é a média das duas
       AVG(CASE WHEN posicao IN ((vagas + 1) / 2, (vagas + 2) / 2) THEN dias END) AS mediana,
       MIN(dias) AS minimo,
       MAX(dias) AS maximo
FROM em_ordem
GROUP BY vinculo, vagas
ORDER BY mediana;
