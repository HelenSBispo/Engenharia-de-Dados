from datetime import date

from comum.relatorio import Relatorio

from . import crud

CPF_Q = 11111111115
CPF_R = 11111111116


def limpar_dados_anteriores(conn):
    with conn.transaction():
        conn.execute("DELETE FROM universidade.leciona WHERE mat_professor IN ('P1600', 'P1700')")
        conn.execute(
            "DELETE FROM universidade.turma WHERE ano = 2019 AND semestre = 1 "
            "AND (cod_disc, numero) IN (('COMP0311', 2), ('COMP0311', 3), ('MAT0064', 2))"
        )
        conn.execute("DELETE FROM universidade.professor WHERE mat_professor IN ('P1600', 'P1700')")
        conn.execute("DELETE FROM universidade.usuario WHERE cpf IN (%s, %s)", (CPF_Q, CPF_R))


class Demonstracao:
    def __init__(self, conn, relatorio):
        self.conn = conn
        self.rel = relatorio

    def operacao(self, titulo, funcao, *args):
        if titulo:
            self.rel.passo(titulo)
        log = []
        try:
            resultado = funcao(self.conn, *args, log=log)
            self.rel.codigo(";\n".join(log) + ";", "sql")
            return resultado
        except Exception as erro:
            self.rel.codigo(";\n".join(log) + ";", "sql")
            self.rel.texto(f"**Resultado:** operação rejeitada pelo SGBD: `{crud.mensagem_erro(erro)}`")
            return None

    def estado(self, titulo, consulta):
        self.rel.passo(titulo)
        self.rel.codigo(consulta, "sql")
        self.rel.tabela(self.conn.execute(consulta).fetchall())


def executar(conn, arquivo=None):
    limpar_dados_anteriores(conn)
    rel = Relatorio("Parte 1 - Evidências do CRUD no PostgreSQL", arquivo)
    rel.texto(
        "Cada operação mostra o comando executado pela aplicação e, em seguida, "
        "o estado da tabela consultado diretamente no banco."
    )
    d = Demonstracao(conn, rel)

    sel_usuario = "SELECT * FROM universidade.usuario WHERE cpf IN (11111111115, 11111111116) ORDER BY cpf"
    rel.secao("Tabela usuario")
    d.estado("Estado inicial", sel_usuario)
    d.operacao("INSERT de dois usuários", crud.inserir, "usuario", {
        "cpf": CPF_Q, "nome": "Prof Q", "data_nascimento": date(1985, 2, 10),
        "email": ["profq@email.com"], "telefone": ["79999990000"], "login": "profq", "senha": "senha16",
    })
    d.operacao("", crud.inserir, "usuario", {
        "cpf": CPF_R, "nome": "Prof R", "data_nascimento": date(1990, 8, 21),
        "email": ["profr@email.com"], "login": "profr", "senha": "senha17",
    })
    d.estado("Depois do INSERT", sel_usuario)
    d.operacao("UPDATE do e-mail e telefone de Prof Q", crud.atualizar, "usuario", {"cpf": CPF_Q}, {
        "email": ["profq@email.com", "profq@academico.ufs.br"], "telefone": ["79999990000", "79988887777"],
    })
    d.estado("Depois do UPDATE", sel_usuario)
    d.operacao("DELETE de Prof R", crud.excluir, "usuario", {"cpf": CPF_R})
    d.estado("Depois do DELETE", sel_usuario)
    d.operacao("Restrição UNIQUE: login repetido", crud.inserir, "usuario", {
        "cpf": 11111111199, "nome": "Login repetido", "login": "profa",
    })

    sel_prof = "SELECT * FROM universidade.professor WHERE mat_professor IN ('P1600', 'P1700') ORDER BY mat_professor"
    rel.secao("Tabela professor")
    d.estado("Estado inicial", sel_prof)
    d.operacao("INSERT de dois professores", crud.inserir, "professor", {
        "mat_professor": "P1600", "cpf": CPF_Q, "departamento": "DCOMP", "formacao": "Doutorado",
        "data_admissao": date(2024, 3, 1), "tipo_jornada_trabalho": "DE", "salario": 6500,
    })
    d.operacao("", crud.inserir, "professor", {
        "mat_professor": "P1700", "departamento": "DMA", "formacao": "Mestrado",
        "tipo_jornada_trabalho": "40h", "salario": 4000,
    })
    d.estado("Depois do INSERT", sel_prof)
    d.operacao("UPDATE do salário e da formação de P1700", crud.atualizar, "professor",
               {"mat_professor": "P1700"}, {"salario": 4500, "formacao": "Doutorado"})
    d.estado("Depois do UPDATE", sel_prof)
    d.operacao("DELETE de P1700", crud.excluir, "professor", {"mat_professor": "P1700"})
    d.estado("Depois do DELETE", sel_prof)
    d.operacao("Restrição de integridade referencial: departamento inexistente", crud.inserir, "professor", {
        "mat_professor": "P1800", "departamento": "DXYZ", "tipo_jornada_trabalho": "20h",
    })
    d.operacao("Restrição de domínio: jornada fora do tipo enumerado", crud.inserir, "professor", {
        "mat_professor": "P1800", "departamento": "DCOMP", "tipo_jornada_trabalho": "30h",
    })

    rel.secao("Tabela turma")
    sel_turma = (
        "SELECT * FROM universidade.turma WHERE ano = 2019 AND semestre = 1 "
        "AND cod_disc IN ('COMP0311', 'MAT0064') ORDER BY id_turma"
    )
    d.estado("Estado inicial", sel_turma)
    nova = d.operacao("INSERT de duas turmas (id_turma gerado pela sequência seq_turma)", crud.inserir,
                      "turma", {"cod_disc": "COMP0311", "numero": 2, "ano": 2019, "semestre": 1})
    outra = d.operacao("", crud.inserir, "turma", {"cod_disc": "MAT0064", "numero": 2, "ano": 2019, "semestre": 1})
    d.estado("Depois do INSERT", sel_turma)
    d.operacao("UPDATE do número da turma de Banco de Dados", crud.atualizar, "turma",
               {"id_turma": nova["id_turma"]}, {"numero": 3})
    d.estado("Depois do UPDATE", sel_turma)
    d.operacao("DELETE da turma de Cálculo I", crud.excluir, "turma", {"id_turma": outra["id_turma"]})
    d.estado("Depois do DELETE", sel_turma)
    d.operacao("Restrição de integridade referencial: semestre não cadastrado", crud.inserir, "turma",
               {"cod_disc": "COMP0311", "numero": 1, "ano": 2030, "semestre": 1})

    rel.secao("Tabela leciona")
    sel_leciona = (
        f"SELECT * FROM universidade.leciona WHERE id_turma IN ({nova['id_turma']}, 23) "
        "ORDER BY id_turma, mat_professor"
    )
    d.estado("Estado inicial", sel_leciona)
    d.operacao("INSERT de dois registros", crud.inserir, "leciona",
               {"id_turma": nova["id_turma"], "mat_professor": "P1600"})
    d.operacao("", crud.inserir, "leciona", {"id_turma": 23, "mat_professor": "P1600"})
    d.estado("Depois do INSERT", sel_leciona)
    d.operacao("UPDATE trocando o professor da turma 23", crud.atualizar, "leciona",
               {"id_turma": 23, "mat_professor": "P1600"}, {"mat_professor": "P1300"})
    d.estado("Depois do UPDATE", sel_leciona)
    d.operacao("DELETE do registro da turma 23", crud.excluir, "leciona", {"id_turma": 23, "mat_professor": "P1300"})
    d.estado("Depois do DELETE", sel_leciona)
    d.operacao("Restrição de chave primária: registro duplicado", crud.inserir, "leciona",
               {"id_turma": nova["id_turma"], "mat_professor": "P1600"})

    rel.secao("Registros que permanecem para a integração (Parte 3)")
    d.estado("Turma criada pelo CRUD com o professor criado pelo CRUD",
             "SELECT t.id_turma, t.cod_disc, t.numero, t.ano, t.semestre, l.mat_professor, u.nome "
             "FROM universidade.turma t JOIN universidade.leciona l ON l.id_turma = t.id_turma "
             "JOIN universidade.professor p ON p.mat_professor = l.mat_professor "
             "JOIN universidade.usuario u ON u.cpf = p.cpf WHERE p.mat_professor = 'P1600'")
    rel.salvar()
