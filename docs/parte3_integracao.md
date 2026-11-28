# Parte 3 - Integração de dados

## 1. Esquema estrela

O esquema modela as turmas de graduação com seus professores, disciplinas, departamentos e semestre. Ele fica no banco `dw_universidade`, no mesmo servidor RDS da Parte 1, no schema `dw`.

```mermaid
erDiagram
    dim_professor ||--o{ fato_turma : leciona
    dim_disciplina ||--o{ fato_turma : oferta
    dim_departamento ||--o{ fato_turma : responsavel
    dim_semestre ||--o{ fato_turma : periodo

    fato_turma {
        bigint sk_fato PK
        int sk_professor FK
        int sk_disciplina FK
        int sk_departamento FK
        int sk_semestre FK
        varchar fonte
        varchar turma
        varchar id_turma_origem
        int matriculados
        numeric media_notas
        int aprovados
        int reprovados
    }
    dim_professor {
        int sk_professor PK
        varchar sistema
        varchar chave
        varchar matricula
        varchar nome
        varchar tipo_jornada
        varchar formacao
        varchar departamento_lotacao
        varchar fonte
    }
    dim_disciplina {
        int sk_disciplina PK
        varchar codigo
        varchar nome
        varchar departamento_responsavel
        int cr_total
        varchar fonte
    }
    dim_departamento {
        int sk_departamento PK
        varchar codigo
        varchar nome
        varchar fonte
    }
    dim_semestre {
        int sk_semestre PK
        smallint ano
        smallint periodo
        varchar descricao
    }
```

| Tabela | Atributos pedidos no enunciado | Chave natural |
|---|---|---|
| `dim_professor` | nome, tipo da jornada, formação, departamento de lotação | `(sistema, chave)` |
| `dim_disciplina` | código, nome, departamento responsável, créditos (`cr_total`) | `codigo` |
| `dim_departamento` | código (sigla) e nome | `codigo` |
| `dim_semestre` | ano e período | `(ano, periodo)` |
| `fato_turma` | professor, disciplina, departamento responsável pela disciplina, semestre; métricas matriculados, média de notas, aprovados (nota >= 5) e reprovados (nota < 5) | |

**Grão da fato:** uma linha por turma e professor. Uma turma com dois docentes gera duas linhas com as mesmas métricas. Por isso guardamos `id_turma_origem` (o `id_turma` do banco universidade ou o número da linha no CSV de turmas): para somar matriculados por turma é preciso contar cada turma uma vez, como na consulta 5 de `sql/estrela/05_consultas.sql`.

Todas as dimensões usam chave substituta (`sk_*`, `GENERATED ALWAYS AS IDENTITY`). Departamento e professor têm um membro `N/I` ("NÃO INFORMADO"), usado quando a fonte não informa o professor da turma ou o departamento da disciplina, para que nenhuma turma fique fora da fato.

## 2. Fontes

| Fonte | Conteúdo usado | Onde chega no stage |
|---|---|---|
| PostgreSQL (Parte 1), banco `universidade` | `usuario`, `professor`, `departamento`, `disciplina`, `semestre`, `turma`, `leciona`, `cursa`, com as linhas originais do script e as inseridas pelo CRUD | `stage.pg_*` |
| MongoDB (Parte 2) | as mesmas 8 coleções, com as linhas originais e as do CRUD | `stage.mg_*` |
| dados.ufs.br, grupo Ensino | Unidades Acadêmicas, Componentes Curriculares, Docentes e Turmas de 2020 a 2026 | `stage.ufs_*` |

Os CSV estão em `parte3_etl/hop/dados/ufs/` com os nomes originais simplificados (`turmas-2020.csv` ... `turmas-2026.csv`). Eles foram baixados de https://dados.ufs.br/group/ensino.

## 3. Regras de integração

**Departamento.** As siglas das unidades acadêmicas da UFS (`sigla`) e o `cod_depto` do banco universidade são o mesmo código (DCOMP, DMA, DFI, DECAT, DEL). A dimensão faz a junção pela sigla: quando o departamento existe nas duas fontes vira um único registro, com o nome oficial da UFS. `DCOM2`, que só existe no script, entra com o nome do banco relacional.

**Disciplina.** Entram os componentes curriculares de graduação (`nivel = 'G'`) e as disciplinas do banco universidade, integrados pelo código. Os 19 códigos do script também existem nos dados da UFS; nesses casos prevalecem nome, departamento e créditos oficiais, e os valores do banco universidade só são usados quando a UFS não informa o campo. Um efeito disso é que `COMP0298` (que no script não tem departamento) passa a ter `DCOMP` como departamento responsável. O departamento responsável da disciplina é sempre um código existente em `dim_departamento` ou `N/I`.

**Professor.** As fontes não compartilham identificador: o CSV de turmas traz apenas o nome dos docentes (separados por vírgula) e o SIAPE do CSV de docentes vem mascarado (`308****`). Por isso a chave natural é composta por `sistema` e `chave`:

- `sistema = 'UFS'`: chave é o nome normalizado (maiúsculas, espaços e apóstrofos repetidos reduzidos). Os atributos vêm do CSV de docentes. Docentes que aparecem nas turmas mas não estão no CSV de docentes (aposentados, substitutos) entram com jornada, formação e lotação `NÃO INFORMADO`;
- `sistema = 'UNIVERSIDADE'`: chave é `mat_professor`, nome vem de `usuario` pelo `cpf`, lotação vem do nome do departamento já integrado.

Os valores foram padronizados no formato da UFS: `20h`, `40h` e `DE` viram `20 HORAS SEMANAIS`, `40 HORAS SEMANAIS` e `DEDICAÇÃO EXCLUSIVA`; a formação fica em maiúsculas (`DOUTORADO`, `MESTRADO`, ...).

**Semestre.** Todos os pares `(ano, periodo)` das turmas de 2020 a 2026 e do banco universidade (tabelas `semestre` e `turma`). Os dados da UFS têm, além dos períodos 1 e 2, os períodos 0, 3 e 4 (cursos de férias e períodos especiais), que foram mantidos.

**Turmas da UFS.** Turmas de 2020 a 2026 cujo componente é de graduação, excluindo as de situação `EXCLUIDA` e `CANCELADA`. A coluna `docentes` é separada por vírgula, gerando uma linha por professor. `matriculados` vem do CSV; média, aprovados e reprovados ficam nulos porque os dados abertos não trazem notas.

**Turmas do banco universidade.** `matriculados` é a quantidade de linhas de `cursa` da turma; `media_notas` é a média das notas não nulas; `aprovados` e `reprovados` contam notas >= 5 e < 5. Se nenhuma nota da turma foi lançada, as três métricas ficam nulas. Turmas sem registro em `leciona` (as cinco de 2019.1 do script) ficam com professor `N/I`.

**PostgreSQL e MongoDB.** Como o banco MongoDB foi carregado a partir do PostgreSQL e depois alterado pelo seu próprio CRUD, os mesmos registros podem estar nas duas fontes. A regra é: o registro do PostgreSQL tem prioridade e o do MongoDB entra quando só existe lá. A coluna `fonte` de cada dimensão e da fato mostra onde o registro foi encontrado (`CSV_UFS`, `RELACIONAL`, `NOSQL` ou combinações como `CSV_UFS+RELACIONAL+NOSQL`). Para cada turma, professor (`leciona`) e notas (`cursa`) são lidos da mesma fonte da turma.

## 4. Pipelines no Apache Hop

O projeto Hop fica em `parte3_etl/hop`. As conexões são metadados do projeto e usam variáveis do ambiente (`config/ambiente.json`):

| Conexão | Tipo | Banco |
|---|---|---|
| `pg_universidade` | PostgreSQL | `universidade` (Parte 1), só leitura |
| `pg_dw` | PostgreSQL | `dw_universidade` (stage e esquema estrela) |
| `mongo_universidade` | MongoDB | banco da Parte 2 |

| Pipeline | Transforms | O que faz |
|---|---|---|
| `01_stage_csv_ufs` | 10 × CSV file input → Table output | Lê unidades, docentes, componentes e os 7 arquivos de turmas e grava em `stage.ufs_*` |
| `02_stage_relacional` | 8 × Table input → Table output | Lê as 8 tabelas do PostgreSQL e grava em `stage.pg_*` |
| `03_stage_nosql` | 8 × MongoDB input → Table output | Lê as 8 coleções do MongoDB e grava em `stage.mg_*` |
| `04_dim_departamento` | Table input → Table output | Integra os departamentos e grava em `dw.dim_departamento` |
| `05_dim_disciplina` | Table input → Table output | Integra as disciplinas |
| `06_dim_professor` | Table input → Table output | Integra os professores |
| `07_dim_semestre` | Table input → Table output | Gera os semestres |
| `08_fato_turma` | Table input → Table output | Monta a fato com as chaves substitutas das dimensões |

O workflow `workflows/carga_estrela.hwf` executa os oito pipelines em sequência e para no primeiro erro.

Os pipelines de stage esvaziam a tabela de destino antes de gravar (opção *Truncate table*), então podem ser repetidos. As dimensões só inserem registros cuja chave natural ainda não está na dimensão, preservando as chaves substitutas já usadas. A fato é recalculada inteira a cada execução. Assim o workflow pode ser executado várias vezes sem duplicar dados, e também funciona com as tabelas vazias, como será na avaliação.

A transformação das dimensões e da fato é feita com SQL dentro do *Table input* sobre o stage. Optamos por isso porque as junções entre as fontes (por exemplo, separar os docentes de cada turma e juntar com o CSV de docentes) ficam mais claras em SQL e o PostgreSQL executa a fato inteira em poucos segundos. As consultas não dependem de estatísticas das tabelas recém-carregadas: as junções grandes usam os índices únicos das dimensões.

## 5. Usuário das rotinas de integração

`sql/estrela/01_banco_e_usuario_etl.sql` cria o banco `dw_universidade` e o usuário `etl_hop`; `sql/estrela/03_permissoes_etl.sql` concede somente o necessário:

| Banco | Permissões do `etl_hop` |
|---|---|
| `universidade` | `CONNECT`, `USAGE` no schema `universidade` e `SELECT` nas tabelas |
| `dw_universidade` | `CONNECT`, `USAGE` nos schemas `stage` e `dw`, `SELECT/INSERT/UPDATE/DELETE/TRUNCATE` nas tabelas e `USAGE/SELECT` nas sequências das colunas identity |

O usuário não é dono das tabelas e não pode alterar a estrutura do esquema.

## 6. Resultado esperado

Na nossa execução de teste, com os CSV deste repositório e depois de rodar as demonstrações das Partes 1 e 2, a carga gerou:

| Tabela | Linhas |
|---|---|
| `dim_departamento` | 234 |
| `dim_disciplina` | 13.002 |
| `dim_professor` | 3.568 |
| `dim_semestre` | 36 |
| `fato_turma` | 92.535 (92.507 da UFS e 28 do banco universidade) |

Os números do banco universidade mudam conforme os registros inseridos ou removidos pelo CRUD.
