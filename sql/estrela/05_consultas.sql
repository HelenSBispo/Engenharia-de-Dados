-- Consultas para conferir a carga no dia da apresentação (banco dw_universidade).

-- 1. Quantidade de linhas em cada tabela do esquema estrela
SELECT 'dim_departamento' AS tabela, count(*) AS linhas FROM dw.dim_departamento
UNION ALL SELECT 'dim_disciplina', count(*) FROM dw.dim_disciplina
UNION ALL SELECT 'dim_professor', count(*) FROM dw.dim_professor
UNION ALL SELECT 'dim_semestre', count(*) FROM dw.dim_semestre
UNION ALL SELECT 'fato_turma', count(*) FROM dw.fato_turma;

-- 2. Origem dos registros de cada dimensão
SELECT 'departamento' AS dimensao, fonte, count(*) FROM dw.dim_departamento GROUP BY fonte
UNION ALL SELECT 'disciplina', fonte, count(*) FROM dw.dim_disciplina GROUP BY fonte
UNION ALL SELECT 'professor', fonte, count(*) FROM dw.dim_professor GROUP BY fonte
ORDER BY 1, 3 DESC;

-- 3. Fatos por fonte
SELECT fonte,
       count(*) AS linhas,
       count(DISTINCT id_turma_origem) AS turmas,
       count(media_notas) AS linhas_com_notas
FROM dw.fato_turma
GROUP BY fonte;

-- 4. Turmas do banco universidade (Parte 1 e Parte 2), incluindo as criadas pelo CRUD
SELECT f.fonte, f.id_turma_origem, d.codigo, d.nome AS disciplina, s.descricao AS semestre,
       p.nome AS professor, f.matriculados, f.media_notas, f.aprovados, f.reprovados
FROM dw.fato_turma f
JOIN dw.dim_disciplina d USING (sk_disciplina)
JOIN dw.dim_semestre s USING (sk_semestre)
JOIN dw.dim_professor p USING (sk_professor)
WHERE f.fonte <> 'CSV_UFS'
ORDER BY f.id_turma_origem::integer;

-- 5. Turmas e alunos matriculados por departamento e semestre.
-- Cada turma é contada uma vez, mesmo quando tem mais de um professor.
WITH turma AS (
    SELECT DISTINCT fonte, id_turma_origem, sk_departamento, sk_semestre, matriculados
    FROM dw.fato_turma
)
SELECT dep.codigo, dep.nome, s.descricao AS semestre,
       count(*) AS turmas, sum(t.matriculados) AS matriculados
FROM turma t
JOIN dw.dim_departamento dep USING (sk_departamento)
JOIN dw.dim_semestre s USING (sk_semestre)
WHERE dep.codigo = 'DCOMP'
GROUP BY dep.codigo, dep.nome, s.ano, s.periodo, s.descricao
ORDER BY s.ano, s.periodo;

-- 6. Professores com mais turmas de graduação entre 2020 e 2026
SELECT p.nome, p.formacao, p.tipo_jornada, p.departamento_lotacao, count(*) AS turmas
FROM dw.fato_turma f
JOIN dw.dim_professor p USING (sk_professor)
JOIN dw.dim_semestre s USING (sk_semestre)
WHERE s.ano BETWEEN 2020 AND 2026 AND p.chave <> 'N/I'
GROUP BY p.sk_professor, p.nome, p.formacao, p.tipo_jornada, p.departamento_lotacao
ORDER BY turmas DESC
LIMIT 10;

-- 7. Taxa de aprovação por disciplina (somente onde há notas)
SELECT d.codigo, d.nome, sum(f.aprovados) AS aprovados, sum(f.reprovados) AS reprovados,
       round(100.0 * sum(f.aprovados) / nullif(sum(f.aprovados) + sum(f.reprovados), 0), 1) AS perc_aprovacao
FROM dw.fato_turma f
JOIN dw.dim_disciplina d USING (sk_disciplina)
WHERE f.aprovados IS NOT NULL
GROUP BY d.codigo, d.nome
ORDER BY d.codigo;
