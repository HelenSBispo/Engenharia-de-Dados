-- Esvazia o esquema estrela e a área de stage para executar a carga do zero.
-- Pode ser executado pelo etl_hop. Com o usuário administrador é possível acrescentar
-- RESTART IDENTITY ao primeiro comando para reiniciar as chaves substitutas.
TRUNCATE dw.fato_turma, dw.dim_professor, dw.dim_disciplina, dw.dim_departamento, dw.dim_semestre;

TRUNCATE stage.ufs_unidade, stage.ufs_docente, stage.ufs_componente, stage.ufs_turma,
         stage.pg_usuario, stage.pg_professor, stage.pg_departamento, stage.pg_disciplina,
         stage.pg_semestre, stage.pg_turma, stage.pg_leciona, stage.pg_cursa,
         stage.mg_usuario, stage.mg_professor, stage.mg_departamento, stage.mg_disciplina,
         stage.mg_semestre, stage.mg_turma, stage.mg_leciona, stage.mg_cursa;
