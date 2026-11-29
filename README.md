# Trabalho Prático de Engenharia de Dados

Universidade Federal de Sergipe - Departamento de Computação
Disciplina: Engenharia de Dados - Professor: André Britto de Carvalho

**Integrantes**

- Antonio Carlos Bispo Cunha
- Helen da Silva Bispo
- José Gustavo Abreu Alves

O trabalho tem três partes:

1. **CRUD relacional** em PostgreSQL (AWS RDS) nas tabelas `usuario`, `professor`, `leciona` e `turma`.
2. **Modelagem e CRUD NoSQL** em MongoDB (AWS) com as 16 tabelas do esquema `universidade` mapeadas e CRUD em `usuario`, `estudante`, `vinculo` e `curso`.
3. **Integração de dados** em um esquema estrela no RDS, preenchido por pipelines do Apache Hop a partir do PostgreSQL, do MongoDB e dos CSV de dados.ufs.br.

## Estrutura

```
.
├── comum/                     configuração (.env) e formatação de saída
├── parte1_postgres/           CRUD PostgreSQL (menu, comandos e demonstração)
├── parte2_mongodb/            esquema, carga, integridade referencial e CRUD MongoDB
├── parte3_etl/hop/            projeto Apache Hop
│   ├── pipelines/             01 a 08 (.hpl)
│   ├── workflows/             carga_estrela.hwf
│   ├── metadata/              conexões e configurações de execução
│   ├── config/                ambiente-exemplo.json
│   └── dados/ufs/             CSV de dados.ufs.br (turmas de 2020 a 2026)
├── sql/
│   ├── relacional/            script universidade e ajuste das sequências
│   └── estrela/               banco do DW, esquema estrela, usuário ETL e consultas
└── docs/
    ├── parte2_modelagem_nosql.md
    ├── parte3_integracao.md
    ├── mongodb_esquema.json
    └── evidencias/            relatórios gerados pelas demonstrações
```

## Requisitos

- Python 3.10 ou superior
- Cliente `psql`
- Apache Hop 2.x (Java 17 ou superior)
- Uma instância PostgreSQL no Amazon RDS e um MongoDB na AWS (EC2 ou MongoDB Atlas com provedor AWS)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # preencha com os dados da AWS
```

## Preparação na AWS

**PostgreSQL (RDS).** Crie uma instância PostgreSQL com acesso público e libere a porta 5432 no security group para os IPs do grupo. Depois crie o banco da Parte 1:

```bash
psql "host=<endpoint-rds> dbname=postgres user=postgres sslmode=require" -c "CREATE DATABASE universidade"
```

**MongoDB (EC2).** Em uma instância Amazon Linux com a porta 27017 liberada para os IPs do grupo:

```bash
sudo dnf install -y docker
sudo systemctl enable --now docker
sudo docker run -d --name mongo --restart unless-stopped -p 27017:27017 \
  -e MONGO_INITDB_ROOT_USERNAME=admin -e MONGO_INITDB_ROOT_PASSWORD='<senha>' mongo:7
```

`MONGO_URI` no `.env` fica `mongodb://admin:<senha>@<dns-publico-ec2>:27017/?authSource=admin`. Se o MongoDB estiver em replica set (como no Atlas), as operações com várias coleções passam a usar transações automaticamente.

## Parte 1 - CRUD no PostgreSQL

Cria o esquema `universidade` com o script da disciplina e ajusta as sequências (o script insere os ids explicitamente, então `seq_turma` e os `SERIAL` precisam começar depois do maior id). **O script começa com `DROP SCHEMA IF EXISTS universidade CASCADE`, então apaga o esquema existente.**

```bash
python -m parte1_postgres criar-banco
```

Menu interativo com as operações de inserir, listar, buscar, atualizar e excluir para as quatro tabelas:

```bash
python -m parte1_postgres
```

As mesmas operações por linha de comando:

```bash
python -m parte1_postgres listar turma --filtro ano=2019
python -m parte1_postgres inserir usuario --dados cpf=11111111120 nome="Prof Z" email=z@email.com,z@ufs.br login=profz
python -m parte1_postgres atualizar usuario --chave cpf=11111111120 --dados telefone=79999999999
python -m parte1_postgres inserir turma --dados cod_disc=COMP0311 numero=4 ano=2019 semestre=1
python -m parte1_postgres inserir leciona --dados id_turma=27 mat_professor=P100
python -m parte1_postgres excluir leciona --chave id_turma=27 mat_professor=P100
```

Para a entrega, a demonstração executa INSERT, SELECT, UPDATE e DELETE em cada tabela, mostra o estado da tabela antes e depois de cada operação e alguns casos rejeitados pelas restrições do banco (chave primária, UNIQUE, chave estrangeira e ENUM). O resultado é salvo em `docs/evidencias/parte1_crud_postgres.md`:

```bash
python -m parte1_postgres demo
```

A demonstração mantém no banco um usuário, um professor (P1600), uma turma e um registro em `leciona`, que depois aparecem no esquema estrela.

## Parte 2 - MongoDB

A pesquisa sobre SGBDs NoSQL, a escolha do MongoDB, o mapeamento de cada tabela e a forma como cada restrição é garantida estão em [docs/parte2_modelagem_nosql.md](docs/parte2_modelagem_nosql.md).

Cria as 16 coleções com validadores `$jsonSchema` e índices e copia todos os dados do PostgreSQL, inclusive as linhas inseridas pelo CRUD da Parte 1. **As coleções são recriadas**, então rode a carga antes de usar o CRUD do MongoDB:

```bash
python -m parte2_mongodb carga
```

Menu interativo e comandos:

```bash
python -m parte2_mongodb
python -m parte2_mongodb listar curso
python -m parte2_mongodb inserir curso --dados nome="Engenharia de Dados" turno=Noturno campus="São Cristóvão" nivel=Graduação
python -m parte2_mongodb atualizar estudante --id E101 --dados mc=8
python -m parte2_mongodb excluir vinculo --id 13
```

No `usuario` o `_id` é o CPF; em `estudante` é a matrícula; em `curso` e `vinculo` é o id numérico (gerado automaticamente quando não informado).

A demonstração registra cada comando enviado ao MongoDB, as verificações de integridade referencial, o conteúdo da coleção depois de cada operação, operações recusadas pelo validador e pelos índices únicos, e a propagação de `ON UPDATE CASCADE`, `ON DELETE SET NULL` e `ON DELETE CASCADE`:

```bash
python -m parte2_mongodb demo
```

O relatório fica em `docs/evidencias/parte2_crud_mongodb.md`.

## Parte 3 - Esquema estrela e Apache Hop

Detalhes do modelo, das regras de integração e dos pipelines em [docs/parte3_integracao.md](docs/parte3_integracao.md).

### Banco do esquema estrela e usuário de integração

Com o usuário administrador do RDS:

```bash
export PGHOST=<endpoint-rds> PGUSER=postgres PGSSLMODE=require PGPASSWORD=<senha-admin>

psql -d postgres -v senha_etl='<senha-do-etl>' -f sql/estrela/01_banco_e_usuario_etl.sql
psql -d dw_universidade -f sql/estrela/02_esquema_estrela.sql
psql -d dw_universidade -f sql/estrela/03_permissoes_etl.sql
```

Isso cria o banco `dw_universidade` com os schemas `stage` e `dw` e o usuário `etl_hop`, que só lê o banco `universidade` e só manipula dados no `dw_universidade`.

### Projeto no Hop

1. Copie `parte3_etl/hop/config/ambiente-exemplo.json` para `parte3_etl/hop/config/ambiente.json` e preencha endpoint, usuário `etl_hop` e senhas (esse arquivo não vai para o Git).
2. Abra o Hop GUI (`hop-gui.sh` ou `hop-gui.bat`).
3. Em **Projects**, adicione um projeto chamado `trabalho-ed` com a pasta `parte3_etl/hop` deste repositório como *Home folder*.
4. Em **Environments**, adicione um ambiente chamado `avaliacao` para o projeto `trabalho-ed`, com o arquivo `config/ambiente.json` como *Configuration file*, e selecione esse ambiente.
5. Em **Metadata**, abra as conexões `pg_universidade`, `pg_dw` e `mongo_universidade` e use **Test** para conferir. Se o MongoDB usar outro usuário ou banco de autenticação, ajuste os campos da conexão `mongo_universidade`. A conexão usa o mecanismo `SCRAM-SHA-256` (o padrão do Hop é `PLAIN`, que o MongoDB recusa com `Exception authenticating MongoCredential{mechanism=PLAIN...}`).
6. Abra `workflows/carga_estrela.hwf` e execute com a configuração `local`.

Pela linha de comando (a partir da pasta do Hop), o mesmo procedimento fica:

```bash
./hop-conf.sh --project=trabalho-ed --project-create --project-home=<repo>/parte3_etl/hop
./hop-conf.sh --environment=avaliacao --environment-create --environment-project=trabalho-ed \
              --environment-config-files=<repo>/parte3_etl/hop/config/ambiente.json
./hop-run.sh --project=trabalho-ed --environment=avaliacao \
             --file=<repo>/parte3_etl/hop/workflows/carga_estrela.hwf --runconfig=local
```

Cada pipeline também pode ser aberto e executado separadamente, na ordem de 01 a 08.

### Roteiro da apresentação

```bash
export PGHOST=<endpoint-rds> PGUSER=etl_hop PGSSLMODE=require PGPASSWORD=<senha-do-etl>
psql -d dw_universidade -f sql/estrela/04_limpar_estrela.sql     # deixa stage e dw vazios
psql -d dw_universidade -f sql/estrela/05_consultas.sql          # mostra as tabelas vazias
# executar workflows/carga_estrela.hwf no Hop
psql -d dw_universidade -f sql/estrela/05_consultas.sql          # contagens, fontes e exemplos
```

A consulta 4 de `05_consultas.sql` lista as turmas vindas do banco universidade, incluindo a turma e o professor criados pelo CRUD da Parte 1.

## Ordem completa de execução

```bash
python -m parte1_postgres criar-banco
python -m parte1_postgres demo
python -m parte2_mongodb carga
python -m parte2_mongodb demo
psql -d postgres -v senha_etl='<senha-do-etl>' -f sql/estrela/01_banco_e_usuario_etl.sql
psql -d dw_universidade -f sql/estrela/02_esquema_estrela.sql
psql -d dw_universidade -f sql/estrela/03_permissoes_etl.sql
# Hop: workflows/carga_estrela.hwf
psql -d dw_universidade -f sql/estrela/05_consultas.sql
```
