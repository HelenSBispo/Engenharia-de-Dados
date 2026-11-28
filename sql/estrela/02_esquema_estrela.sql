-- Executar no banco dw_universidade com o usuário administrador.
-- stage: área de pouso onde os pipelines copiam os dados de cada fonte sem transformação.
-- dw: esquema estrela com as dimensões e a tabela de fatos.

CREATE SCHEMA IF NOT EXISTS stage;
CREATE SCHEMA IF NOT EXISTS dw;

-- Fonte: arquivos CSV do portal dados.ufs.br (todas as colunas como texto, tipadas no ETL)
CREATE TABLE stage.ufs_unidade (
    id_unidade      text,
    nome            text,
    sigla           text,
    tipo_academica  text
);

CREATE TABLE stage.ufs_docente (
    siape                  text,
    nome                   text,
    tipo_jornada_trabalho  text,
    formacao               text,
    lotacao                text
);

CREATE TABLE stage.ufs_componente (
    id_componente  text,
    nivel          text,
    codigo         text,
    nome           text,
    departamento   text,
    cr_total       text
);

CREATE TABLE stage.ufs_turma (
    linha              bigint GENERATED ALWAYS AS IDENTITY,
    codigo_componente  text,
    componente         text,
    codigo_turma       text,
    ano                text,
    periodo            text,
    docentes           text,
    matriculados       text,
    situacao_turma     text
);

-- Fonte: banco relacional da Parte 1 (pg_*) e banco MongoDB da Parte 2 (mg_*)
CREATE TABLE stage.pg_usuario (
    cpf   text,
    nome  text
);

CREATE TABLE stage.pg_professor (
    mat_professor          text,
    cpf                    text,
    departamento           text,
    formacao               text,
    tipo_jornada_trabalho  text
);

CREATE TABLE stage.pg_departamento (
    cod_depto  text,
    nome       text
);

CREATE TABLE stage.pg_disciplina (
    cod_disc           text,
    nome               text,
    creditos           integer,
    depto_responsavel  text
);

CREATE TABLE stage.pg_semestre (
    ano       integer,
    semestre  integer
);

CREATE TABLE stage.pg_turma (
    id_turma  integer,
    cod_disc  text,
    numero    integer,
    ano       integer,
    semestre  integer
);

CREATE TABLE stage.pg_leciona (
    id_turma       integer,
    mat_professor  text
);

CREATE TABLE stage.pg_cursa (
    mat_estudante  text,
    id_turma       integer,
    nota           numeric
);

CREATE TABLE stage.mg_usuario      (LIKE stage.pg_usuario);
CREATE TABLE stage.mg_professor    (LIKE stage.pg_professor);
CREATE TABLE stage.mg_departamento (LIKE stage.pg_departamento);
CREATE TABLE stage.mg_disciplina   (LIKE stage.pg_disciplina);
CREATE TABLE stage.mg_semestre     (LIKE stage.pg_semestre);
CREATE TABLE stage.mg_turma        (LIKE stage.pg_turma);
CREATE TABLE stage.mg_leciona      (LIKE stage.pg_leciona);
CREATE TABLE stage.mg_cursa        (LIKE stage.pg_cursa);

-- Esquema estrela
CREATE TABLE dw.dim_departamento (
    sk_departamento  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo           varchar(15)  NOT NULL UNIQUE,
    nome             varchar(150) NOT NULL,
    fonte            varchar(40)  NOT NULL
);

CREATE TABLE dw.dim_disciplina (
    sk_disciplina             integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo                    varchar(15)  NOT NULL UNIQUE,
    nome                      varchar(200) NOT NULL,
    departamento_responsavel  varchar(15)  NOT NULL,
    cr_total                  integer CHECK (cr_total >= 0),
    fonte                     varchar(40)  NOT NULL
);

CREATE TABLE dw.dim_professor (
    sk_professor          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sistema               varchar(15)  NOT NULL,
    chave                 varchar(150) NOT NULL,
    matricula             varchar(15),
    nome                  varchar(150) NOT NULL,
    tipo_jornada          varchar(30)  NOT NULL,
    formacao              varchar(30)  NOT NULL,
    departamento_lotacao  varchar(150) NOT NULL,
    fonte                 varchar(40)  NOT NULL,
    UNIQUE (sistema, chave)
);

CREATE TABLE dw.dim_semestre (
    sk_semestre  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ano          smallint   NOT NULL,
    periodo      smallint   NOT NULL,
    descricao    varchar(7) NOT NULL,
    UNIQUE (ano, periodo)
);

CREATE TABLE dw.fato_turma (
    sk_fato          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sk_professor     integer NOT NULL REFERENCES dw.dim_professor (sk_professor),
    sk_disciplina    integer NOT NULL REFERENCES dw.dim_disciplina (sk_disciplina),
    sk_departamento  integer NOT NULL REFERENCES dw.dim_departamento (sk_departamento),
    sk_semestre      integer NOT NULL REFERENCES dw.dim_semestre (sk_semestre),
    fonte            varchar(20) NOT NULL,
    turma            varchar(30) NOT NULL,
    id_turma_origem  varchar(20) NOT NULL,
    matriculados     integer NOT NULL CHECK (matriculados >= 0),
    media_notas      numeric(4, 2) CHECK (media_notas BETWEEN 0 AND 10),
    aprovados        integer CHECK (aprovados >= 0),
    reprovados       integer CHECK (reprovados >= 0)
);

CREATE INDEX ix_fato_professor    ON dw.fato_turma (sk_professor);
CREATE INDEX ix_fato_disciplina   ON dw.fato_turma (sk_disciplina);
CREATE INDEX ix_fato_departamento ON dw.fato_turma (sk_departamento);
CREATE INDEX ix_fato_semestre     ON dw.fato_turma (sk_semestre);

COMMENT ON TABLE dw.fato_turma IS
    'Grão: uma linha por turma de graduação e professor. Turmas com mais de um docente geram uma linha por docente.';
COMMENT ON COLUMN dw.fato_turma.id_turma_origem IS
    'id_turma no banco universidade ou número da linha do CSV de turmas. Permite contar turmas sem repetir as de vários docentes.';
COMMENT ON COLUMN dw.fato_turma.media_notas IS 'Disponível apenas para a fonte universidade (tabela cursa).';
COMMENT ON COLUMN dw.fato_turma.aprovados IS 'Alunos com nota >= 5. Nulo quando a turma não possui notas.';
COMMENT ON COLUMN dw.fato_turma.reprovados IS 'Alunos com nota < 5. Nulo quando a turma não possui notas.';
COMMENT ON COLUMN dw.dim_professor.sistema IS
    'UFS para docentes dos dados abertos (chave = nome) e UNIVERSIDADE para o banco da disciplina (chave = mat_professor).';
