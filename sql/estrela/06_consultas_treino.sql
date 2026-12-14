-- ============================================================
-- CONSULTAS DO TREINO DA APRESENTAÇÃO (esquema estrela: dw)
-- Rode no psql conectado ao banco dw_universidade
-- ============================================================

-- 1) Listar todas as tabelas do esquema estrela
SELECT table_name AS tabela
FROM information_schema.tables
WHERE table_schema = 'dw'
ORDER BY 1;

-- 2) "Pegar tudo" de uma tabela (o LIMIT evita milhares de linhas na tela)
SELECT * FROM dw.dim_departamento LIMIT 10;
SELECT * FROM dw.dim_disciplina   LIMIT 10;
SELECT * FROM dw.dim_professor    LIMIT 10;
SELECT * FROM dw.dim_semestre;
SELECT * FROM dw.fato_turma       LIMIT 10;

-- 3) Quantas linhas tem cada tabela
SELECT 'dim_departamento' AS tabela, count(*) FROM dw.dim_departamento
UNION ALL SELECT 'dim_disciplina', count(*) FROM dw.dim_disciplina
UNION ALL SELECT 'dim_professor',  count(*) FROM dw.dim_professor
UNION ALL SELECT 'dim_semestre',   count(*) FROM dw.dim_semestre
UNION ALL SELECT 'fato_turma',     count(*) FROM dw.fato_turma;

-- 4) Disciplina (COMP) com vários professores numa mesma turma
SELECT d.codigo, d.nome, s.descricao AS semestre, f.turma,
       count(DISTINCT f.sk_professor) AS qtd_professores,
       string_agg(DISTINCT p.nome, ' | ') AS professores
FROM dw.fato_turma f
JOIN dw.dim_disciplina d USING (sk_disciplina)
JOIN dw.dim_semestre  s USING (sk_semestre)
JOIN dw.dim_professor p USING (sk_professor)
WHERE d.codigo LIKE 'COMP%'
GROUP BY d.codigo, d.nome, s.descricao, f.turma, f.id_turma_origem
HAVING count(DISTINCT f.sk_professor) > 1
ORDER BY qtd_professores DESC, d.codigo
LIMIT 10;

-- 5) Todos os professores de UMA disciplina (troque o código)
SELECT DISTINCT p.nome AS professor
FROM dw.fato_turma f
JOIN dw.dim_disciplina d USING (sk_disciplina)
JOIN dw.dim_professor p USING (sk_professor)
WHERE d.codigo = 'COMP0334'
ORDER BY 1;

-- 6) Disciplinas SEM professor (ex.: RMU... da Residência Multiprofissional)
SELECT d.codigo, d.nome, s.descricao AS semestre, f.turma, p.nome AS professor
FROM dw.fato_turma f
JOIN dw.dim_disciplina d USING (sk_disciplina)
JOIN dw.dim_semestre  s USING (sk_semestre)
JOIN dw.dim_professor p USING (sk_professor)
WHERE p.chave = 'N/I'
ORDER BY d.codigo
LIMIT 20;

-- 7) Só as RMU sem professor
SELECT d.codigo, d.nome, s.descricao AS semestre, p.nome AS professor
FROM dw.fato_turma f
JOIN dw.dim_disciplina d USING (sk_disciplina)
JOIN dw.dim_semestre  s USING (sk_semestre)
JOIN dw.dim_professor p USING (sk_professor)
WHERE d.codigo LIKE 'RMU%' AND p.chave = 'N/I'
ORDER BY d.codigo
LIMIT 20;

-- 8) A turma que veio do nosso banco (Parte 1 + Parte 2): Prof Q
SELECT f.fonte, d.codigo, d.nome, s.descricao, p.nome AS professor, f.matriculados, f.media_notas
FROM dw.fato_turma f
JOIN dw.dim_disciplina d USING (sk_disciplina)
JOIN dw.dim_semestre  s USING (sk_semestre)
JOIN dw.dim_professor p USING (sk_professor)
WHERE f.fonte LIKE 'RELACIONAL%'
ORDER BY f.id_turma_origem::int;
