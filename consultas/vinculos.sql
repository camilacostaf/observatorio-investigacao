-- Que vínculo se oferece?
SELECT vinculo, COUNT(*) AS vagas
FROM observatorio
WHERE primeira_vez_visto BETWEEN :inicio AND :fim
GROUP BY vinculo
ORDER BY vagas DESC;
