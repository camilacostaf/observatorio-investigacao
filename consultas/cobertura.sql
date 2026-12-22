-- Em que números se pode confiar neste período?
SELECT
    COUNT(*)                                               AS vagas,
    SUM(data_abertura IS NULL OR prazo IS NULL)            AS sem_duracao,
    (SELECT COUNT(*) FROM observatorio AS o
     JOIN vaga_areas AS a ON a.vaga_id = o.id
     WHERE a.area = 'a confirmar'
       AND o.primeira_vez_visto BETWEEN :inicio AND :fim)  AS sem_area,
    (SELECT COUNT(*) FROM fontes WHERE entrou_em <= :fim)  AS fontes,
    -- só estas servem para comparar um período com outro
    (SELECT COUNT(*) FROM fontes WHERE entrou_em <= :inicio) AS fontes_o_periodo_todo
FROM observatorio
WHERE primeira_vez_visto BETWEEN :inicio AND :fim;
