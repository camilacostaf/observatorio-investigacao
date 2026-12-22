-- O vínculo muda conforme o tipo de instituição?
-- tipo_de_instituicao() é uma função nossa, escrita em observatorio.py.
SELECT tipo_de_instituicao(instituicao) AS grupo, vinculo, COUNT(*) AS vagas
FROM observatorio
WHERE primeira_vez_visto BETWEEN :inicio AND :fim
GROUP BY grupo, vinculo;
