-- O script original insere turmas, cursos e vínculos com o identificador explícito,
-- então as sequências continuam em 1. Sem este ajuste o primeiro INSERT feito pelo
-- CRUD tentaria reutilizar id_turma = 1 e falharia por violação de chave primária.
SELECT setval('universidade.seq_turma', COALESCE((SELECT MAX(id_turma) FROM universidade.turma), 0) + 1, false);
SELECT setval(pg_get_serial_sequence('universidade.curso', 'idcurso'), COALESCE((SELECT MAX(idcurso) FROM universidade.curso), 0) + 1, false);
SELECT setval(pg_get_serial_sequence('universidade.vinculo', 'idvinculo'), COALESCE((SELECT MAX(idvinculo) FROM universidade.vinculo), 0) + 1, false);
SELECT setval(pg_get_serial_sequence('universidade.sala', 'id_sala'), COALESCE((SELECT MAX(id_sala) FROM universidade.sala), 0) + 1, false);
SELECT setval(pg_get_serial_sequence('universidade.horario', 'id_horario'), COALESCE((SELECT MAX(id_horario) FROM universidade.horario), 0) + 1, false);
