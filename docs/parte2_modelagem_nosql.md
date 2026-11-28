# Parte 2 - Projeto lógico NoSQL

## 1. Pesquisa sobre SGBDs NoSQL

Os SGBDs NoSQL costumam ser agrupados pelo modelo de dados que usam para representar a informação. Estudamos as quatro famílias mais citadas na literatura (Sadalage e Fowler, *NoSQL Distilled*; Elmasri e Navathe, *Sistemas de Banco de Dados*, cap. 24) e a documentação oficial de cada sistema.

| Família | Exemplos | Como os dados são representados | Consultas | Esquema e restrições |
|---|---|---|---|---|
| Chave-valor | Redis, Amazon DynamoDB, Riak | Pares chave → valor; o valor é opaco para o banco (texto, hash, lista) | Acesso pela chave; DynamoDB permite índices secundários | Sem esquema; restrições ficam na aplicação |
| Documentos | MongoDB, CouchDB, Amazon DocumentDB | Documentos JSON/BSON agrupados em coleções; aceitam subdocumentos e arrays | Filtros por qualquer campo, índices, agregação (`$group`, `$lookup`) | Esquema flexível, mas o MongoDB permite validação com `$jsonSchema`, índices únicos e transações multi-documento |
| Colunar (família de colunas) | Apache Cassandra, HBase, ScyllaDB | Linhas identificadas por chave de partição, com famílias de colunas esparsas | Consultas definidas pela chave de partição; modelagem orientada às consultas | Tabelas com tipos, sem chaves estrangeiras nem junções |
| Grafos | Neo4j, Amazon Neptune, JanusGraph | Nós e arestas com propriedades | Linguagens de travessia (Cypher, Gremlin) | Restrições de unicidade e existência em propriedades |

Para o esquema `universidade`, que é fortemente relacional (16 tabelas, chaves compostas e várias chaves estrangeiras), o modelo chave-valor e o colunar exigiriam duplicar dados para cada consulta e não ajudam a garantir restrições. O modelo de grafos representaria bem os relacionamentos, mas não atende ao enunciado. Escolhemos o **MongoDB**, exigido pelo trabalho e também o mais adequado entre as opções, porque:

- representa cada linha como um documento, mantendo os mesmos atributos do modelo relacional;
- aceita arrays, o que resolve diretamente os atributos multivalorados `email` e `telefone` de `usuario`;
- possui validação de esquema (`$jsonSchema`), índices únicos simples, compostos e parciais, e transações multi-documento (a partir da versão 4.0, em replica set);
- tem conector nativo no Apache Hop (transform *MongoDB Input*), usado na Parte 3;
- pode ser hospedado na AWS em uma instância EC2 ou no MongoDB Atlas com provedor AWS.

## 2. Métodos de mapeamento do relacional para documentos

Encontramos três abordagens principais:

1. **Mapeamento direto com referências (normalizado).** Cada tabela vira uma coleção, cada linha um documento e as chaves estrangeiras continuam como campos que guardam o valor da chave referenciada. É o caminho recomendado quando as entidades são acessadas e alteradas de forma independente e quando é preciso evitar duplicação.
2. **Incorporação (embedding).** Entidades dependentes são guardadas dentro do documento pai, por exemplo os vínculos dentro do estudante. A documentação do MongoDB indica essa opção para relacionamentos 1:1 e 1:N com poucos filhos, lidos sempre junto com o pai e sem vida própria.
3. **Modelagem orientada à carga de trabalho.** Parte das consultas mais frequentes e aplica padrões (*extended reference*, *subset*, *bucket*) para duplicar só o que é necessário para cada leitura.

As regras usuais para relacionamentos são: 1:1 pode ser incorporado ou mantido no mesmo documento; 1:N pode ser incorporado (lado N pequeno e dependente) ou referenciado (lado N grande ou independente); N:N vira array de referências ou uma coleção associativa quando o relacionamento tem atributos.

### Decisão do grupo

Usamos o **mapeamento direto com referências**: uma coleção por tabela, 16 coleções no total. Os motivos foram:

- o enunciado pede que todas as tabelas sejam representadas e que `usuario`, `estudante`, `vinculo` e `curso` tenham CRUD próprio. Se `vinculo` fosse incorporado em `estudante`, a estrutura `vinculo` deixaria de existir de forma independente;
- `vinculo`, `leciona`, `cursa`, `plano` e `alocacao` são entidades associativas, algumas com atributos (nota, status, datas), e ficam melhor como coleções próprias;
- `usuario` é compartilhado entre `professor` e `estudante`. Incorporar os dados do usuário nos dois lados criaria cópias que precisariam ser atualizadas juntas;
- a Parte 3 lê as mesmas estruturas no PostgreSQL e no MongoDB, então manter os mesmos atributos simplifica a integração.

A única desnormalização aproveitada foi a natural do documento: `email` e `telefone` já eram arrays (`VARCHAR[]`) no PostgreSQL e continuam como arrays de strings.

## 3. Mapeamento das tabelas

Regras gerais:

- chave primária simples vira o `_id` do documento, que o MongoDB já garante ser único (por exemplo, o `cpf` em `usuario` e o `mat_professor` em `professor`);
- chave primária composta (`plano`, `semestre`, `leciona`, `alocacao`, `cursa`) fica como campos normais com um índice único composto, e o `_id` é um `ObjectId` gerado pelo banco;
- colunas `SERIAL` e a sequência `seq_turma` são emuladas pela coleção `contadores`, incrementada de forma atômica com `findOneAndUpdate` e `$inc`;
- os nomes dos campos são os mesmos das colunas (em minúsculas, como o PostgreSQL guarda).

| Tabela | Coleção | `_id` | Demais restrições de chave |
|---|---|---|---|
| usuario | usuario | cpf (string) | índice único parcial em `login` |
| professor | professor | mat_professor | índice único parcial em `cpf` |
| departamento | departamento | cod_depto | |
| curso | curso | idcurso (contador) | índice único `(nome, turno, campus, nivel)` |
| estudante | estudante | mat_estudante | índice único parcial em `cpf` |
| vinculo | vinculo | idvinculo (contador) | |
| projeto | projeto | id_projeto | |
| plano | plano | ObjectId | índice único `(mat_estudante, ano)` |
| disciplina | disciplina | cod_disc | |
| semestre | semestre | ObjectId | índice único `(ano, semestre)` |
| sala | sala | id_sala (contador) | |
| horario | horario | id_horario (contador) | |
| turma | turma | id_turma (contador) | índice único `(cod_disc, numero, semestre, ano)` |
| leciona | leciona | ObjectId | índice único `(id_turma, mat_professor)` |
| alocacao | alocacao | ObjectId | índices únicos `(id_turma, id_horario)` e `(id_horario, id_sala)` |
| cursa | cursa | ObjectId | índice único `(mat_estudante, id_turma)` |

Conversão de tipos:

| PostgreSQL | MongoDB | Observação |
|---|---|---|
| `tipo_cpf` = NUMERIC(13) | string com `pattern: ^[0-9]{1,13}$` | preserva os dígitos sem risco de arredondamento |
| `matricula` = VARCHAR(7), VARCHAR(n) | string com `maxLength` | |
| INT, SMALLINT, SERIAL | int / long | |
| REAL, FLOAT | number | |
| DECIMAL(2) (`estudante.mc`) | int entre -99 e 99 | DECIMAL(2) tem escala zero |
| DATE | date (meia-noite UTC) | |
| VARCHAR[] | array de strings | |
| tipos ENUM | string com `enum` | |

O conteúdo completo dos validadores e índices está em [`mongodb_esquema.json`](mongodb_esquema.json), gerado a partir de `parte2_mongodb/esquema.py` com `python -m parte2_mongodb esquema`.

## 4. Como garantimos cada restrição

### Restrição de chave

- **Chave primária:** o `_id` é único por definição. Para chaves compostas criamos índices únicos compostos com o nome da constraint original (`pk_leciona`, `pk_cursa`, ...).
- **UNIQUE:** índices únicos (`uq_curso`, `uq_turma`, `uq_alocacao`). No PostgreSQL um `UNIQUE` aceita vários `NULL`; no MongoDB um índice único trata `null` como valor. Para `usuario.login`, `professor.cpf` e `estudante.cpf` usamos índice único **parcial** (`partialFilterExpression: {campo: {$type: "string"}}`), que só indexa documentos com valor preenchido e reproduz o comportamento do PostgreSQL. No índice composto de `curso` mantivemos o índice comum, que é um pouco mais restritivo quando `campus` ou `nivel` são nulos.

### NOT NULL

Cada coleção tem um validador `$jsonSchema` com `validationLevel: strict` e `validationAction: error`. Campos `NOT NULL` e campos de chave primária aparecem em `required` e seu `bsonType` não inclui `null`. Os demais aceitam `null`.

### Restrição de domínio

Também pelo `$jsonSchema`:

- `bsonType` restringe o tipo de cada campo;
- `enum` reproduz os tipos enumerados (`tipo_jornada`, `tipo_formacao`, `tipo_grau`, `tipo_nivel`, `tipo_turno`, `status_estudante`);
- `maxLength` reproduz os tamanhos de VARCHAR e do domínio `matricula`;
- `pattern` reproduz o domínio `tipo_cpf`;
- `minimum`/`maximum` reproduzem `CHECK (1 <= creditos AND creditos < 12)` e o intervalo de DECIMAL(2);
- `minimum: 0` com `exclusiveMinimum: true` reproduz `CHECK (orcamento > 0)`;
- `additionalProperties: false` impede campos que não existem na tabela, o que deixa a coleção com estrutura fixa como uma tabela.

### Integridade referencial

O MongoDB não possui chave estrangeira. Implementamos a integridade na aplicação (`parte2_mongodb/integridade.py`), a partir de uma lista com as 17 chaves estrangeiras do script e suas ações:

- **Inserção e atualização:** antes de gravar, a aplicação procura o documento referenciado (`findOne`) para cada chave estrangeira preenchida. Se não existir, a operação é recusada, como acontece com `MATCH SIMPLE` no PostgreSQL (valores nulos não são verificados).
- **Exclusão:** antes de excluir, a aplicação verifica todos os documentos que apontam para o registro e aplica a ação definida no script: `ON DELETE CASCADE` exclui os dependentes (recursivamente), `ON DELETE SET NULL` limpa o campo e `NO ACTION` recusa a exclusão. A verificação é feita inteira antes de qualquer escrita, então um `SET NULL` em campo obrigatório (caso de `plano.mat_estudante`, que é chave) recusa a operação sem alterar nada, como no PostgreSQL.
- **Troca de chave:** como o `_id` é imutável, alterar o `cpf` de um usuário (ou a chave de estudante, curso e vínculo) é feito com exclusão do documento antigo, inserção do novo e propagação para os documentos que o referenciam (`ON UPDATE CASCADE`).
- **Atomicidade:** quando o servidor é um replica set, todas as etapas de uma operação são feitas dentro de uma transação multi-documento. Em servidor standalone não há transações e as etapas são executadas em sequência.

A limitação dessa abordagem é que a integridade só é garantida para escritas feitas pela aplicação. Um comando executado direto no `mongosh` respeita chave, NOT NULL e domínio (que estão no banco), mas não a integridade referencial.

## 5. Implementação

| Arquivo | Conteúdo |
|---|---|
| `parte2_mongodb/esquema.py` | validadores `$jsonSchema` e índices das 16 coleções |
| `parte2_mongodb/integridade.py` | chaves estrangeiras e ações referenciais |
| `parte2_mongodb/carga.py` | cópia de todas as tabelas do PostgreSQL para o MongoDB, incluindo as linhas criadas pelo CRUD da Parte 1 |
| `parte2_mongodb/crud.py` | inserir, listar, buscar, atualizar e excluir em `usuario`, `estudante`, `vinculo` e `curso` |
| `parte2_mongodb/demonstracao.py` | roteiro que executa cada método e registra o efeito no banco |

As evidências da execução ficam em `docs/evidencias/parte2_crud_mongodb.md`, gerado pelo comando `python -m parte2_mongodb demo`.

## Referências

- MongoDB. *Data Modeling*. https://www.mongodb.com/docs/manual/data-modeling/
- MongoDB. *Schema Validation*. https://www.mongodb.com/docs/manual/core/schema-validation/
- MongoDB. *Unique Indexes* e *Partial Indexes*. https://www.mongodb.com/docs/manual/core/index-unique/
- MongoDB. *Transactions*. https://www.mongodb.com/docs/manual/core/transactions/
- SADALAGE, P.; FOWLER, M. *NoSQL Distilled*. Addison-Wesley, 2012.
- ELMASRI, R.; NAVATHE, S. *Sistemas de Banco de Dados*. 7. ed. Pearson, 2018.
