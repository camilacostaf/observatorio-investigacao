-- Que vínculo se oferece a quem tem cada grau?
-- O grau é o mínimo exigido. Ver descobrir_grau, em limpeza.py.
SELECT CASE g.grau WHEN 'desconhecido' THEN 'não informado' ELSE g.grau END AS grupo,
       o.vinculo, COUNT(*) AS vagas
FROM observatorio AS o
JOIN vaga_graus AS g ON g.vaga_id = o.id
WHERE o.primeira_vez_visto BETWEEN :inicio AND :fim
GROUP BY g.grau, o.vinculo;
