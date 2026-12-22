-- O vínculo muda conforme a área?
-- Uma vaga que aceita três áreas conta nas três: a soma passa do total de vagas.
SELECT a.area AS grupo, o.vinculo, COUNT(*) AS vagas
FROM observatorio AS o
JOIN vaga_areas AS a ON a.vaga_id = o.id
WHERE o.primeira_vez_visto BETWEEN :inicio AND :fim
GROUP BY a.area, o.vinculo;
