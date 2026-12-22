-- Em que números se pode confiar neste período?
SELECT
    COUNT(*)                                               AS vagas,
    SUM(data_abertura IS NULL OR prazo IS NULL)            AS sem_duracao,
    (SELECT COUNT(*) FROM observatorio AS o
     JOIN vaga_areas AS a ON a.vaga_id = o.id
     WHERE a.area = 'a confirmar'
       AND o.primeira_vez_visto BETWEEN :inicio AND :fim)  AS sem_area,
    -- vistas no dia em que a fonte entrou: já estavam abertas, não são novas
    (SELECT COUNT(*) FROM observatorio AS o
     JOIN fontes AS f ON f.nome = o.fonte AND f.entrou_em = o.primeira_vez_visto
     WHERE o.primeira_vez_visto BETWEEN :inicio AND :fim)  AS ja_abertas,
    (SELECT COUNT(*) FROM fontes WHERE entrou_em <= :fim)  AS fontes
FROM observatorio
WHERE primeira_vez_visto BETWEEN :inicio AND :fim;
