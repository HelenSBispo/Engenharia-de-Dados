from datetime import datetime

from comum.relatorio import Relatorio

from . import crud
from .conexao import suporta_transacao

USUARIOS = ["22222222214", "22222222215", "22222222216", "22222222217"]
ESTUDANTES = ["E114", "E115", "E116"]
CURSOS = ["Ciência de Dados", "Matemática"]


def limpar_dados_anteriores(db):
    db.vinculo.delete_many({"mat_estudante": {"$in": ESTUDANTES}})
    cursos = [c["_id"] for c in db.curso.find({"nome": {"$in": CURSOS}, "campus": "São Cristóvão"})]
    db.vinculo.delete_many({"curso": {"$in": cursos}})
    db.curso.delete_many({"_id": {"$in": cursos}})
    db.cursa.delete_many({"mat_estudante": {"$in": ESTUDANTES}})
    db.estudante.delete_many({"_id": {"$in": ESTUDANTES}})
    db.usuario.delete_many({"_id": {"$in": USUARIOS}})


class Demonstracao:
    def __init__(self, cliente, db, relatorio):
        self.cliente = cliente
        self.db = db
        self.rel = relatorio

    def operacao(self, titulo, funcao, *args):
        if titulo:
            self.rel.passo(titulo)
        log = []
        try:
            if funcao in (crud.inserir, crud.atualizar, crud.excluir):
                resultado = funcao(self.cliente, self.db, *args, log=log)
            else:
                resultado = funcao(self.db, *args, log=log)
            self.rel.codigo("\n".join(log), "js")
            return resultado
        except Exception as erro:
            self.rel.codigo("\n".join(log), "js")
            self.rel.texto(f"**Resultado:** operação rejeitada: `{crud.mensagem_erro(erro)}`")
            return None

    def estado(self, titulo, colecao, filtro):
        self.rel.passo(titulo)
        self.rel.codigo(f"db.{colecao}.find({crud.json(filtro)})", "js")
        documentos = list(self.db[colecao].find(filtro).sort("_id", 1))
        self.rel.codigo("\n".join(crud.json(d) for d in documentos) or "(nenhum documento)", "json")


def executar(cliente, db, arquivo=None):
    limpar_dados_anteriores(db)
    rel = Relatorio("Parte 2 - Evidências do CRUD no MongoDB", arquivo)
    modo = "com transações (replica set)" if suporta_transacao(cliente) else "sem transações (servidor standalone)"
    rel.texto(
        f"Servidor MongoDB {db.client.server_info().get('version', '')}, executado {modo}. "
        "Cada passo mostra os comandos enviados pela aplicação, incluindo as verificações de "
        "integridade referencial, e depois o conteúdo da coleção."
    )
    d = Demonstracao(cliente, db, rel)

    filtro_usuario = {"_id": {"$in": USUARIOS}}
    rel.secao("Coleção usuario")
    d.estado("Estado inicial", "usuario", filtro_usuario)
    d.operacao("insertOne de dois usuários", crud.inserir, "usuario", {
        "_id": "22222222214", "nome": "Barbara Liskov", "data_nascimento": datetime(1939, 11, 7),
        "email": ["liskov@email.com"], "login": "barbara", "senha": "s13",
    })
    d.operacao("", crud.inserir, "usuario", {
        "_id": "22222222215", "nome": "Margaret Hamilton", "data_nascimento": datetime(1936, 8, 17),
        "email": ["hamilton@email.com"], "telefone": ["79991112222"], "login": "margaret", "senha": "s14",
    })
    d.estado("Depois do insert", "usuario", filtro_usuario)
    d.operacao("updateOne dos e-mails de Barbara Liskov", crud.atualizar, "usuario", "22222222214",
               {"email": ["liskov@email.com", "liskov@mit.edu"], "telefone": ["79993334444"]})
    d.estado("Depois do update", "usuario", filtro_usuario)
    d.operacao("deleteOne de Margaret Hamilton", crud.excluir, "usuario", "22222222215")
    d.estado("Depois do delete", "usuario", filtro_usuario)
    d.operacao("Restrição de chave: login já usado (índice único uq_usuario_login)", crud.inserir, "usuario", {
        "_id": "22222222299", "nome": "Login repetido", "login": "ada",
    })
    d.operacao("Restrição de chave: _id (cpf) repetido", crud.inserir, "usuario", {
        "_id": "22222222201", "nome": "CPF repetido",
    })
    d.operacao("Restrição de domínio: cpf com letras", crud.inserir, "usuario", {
        "_id": "2222A222", "nome": "CPF inválido",
    })
    d.operacao("Restrição NOT NULL: usuário sem nome", crud.inserir, "usuario", {"_id": "22222222298"})

    filtro_estudante = {"_id": {"$in": ESTUDANTES}}
    rel.secao("Coleção estudante")
    d.estado("Estado inicial", "estudante", filtro_estudante)
    d.operacao("insertOne de dois estudantes", crud.inserir, "estudante",
               {"_id": "E114", "cpf": "22222222214", "mc": 8, "ano_ingresso": 2025})
    d.operacao("", crud.inserir, "estudante", {"_id": "E115", "mc": 6, "ano_ingresso": 2025})
    d.estado("Depois do insert", "estudante", filtro_estudante)
    d.operacao("updateOne da média de E114", crud.atualizar, "estudante", "E114", {"mc": 9})
    d.estado("Depois do update", "estudante", filtro_estudante)
    d.operacao("deleteOne de E115", crud.excluir, "estudante", "E115")
    d.estado("Depois do delete", "estudante", filtro_estudante)
    d.operacao("Integridade referencial: cpf que não existe em usuario", crud.inserir, "estudante",
               {"_id": "E116", "cpf": "99999999999", "ano_ingresso": 2025})
    d.operacao("Restrição de domínio: mc fora de DECIMAL(2)", crud.inserir, "estudante",
               {"_id": "E116", "mc": 150, "ano_ingresso": 2025})

    filtro_curso = {"nome": {"$in": CURSOS}}
    rel.secao("Coleção curso")
    d.estado("Estado inicial", "curso", filtro_curso)
    ciencia = d.operacao("insertOne de dois cursos (_id gerado pelo contador, como o SERIAL)", crud.inserir,
                         "curso", {"nome": "Ciência de Dados", "grau": "Bacharelado", "turno": "Noturno",
                                   "campus": "São Cristóvão", "nivel": "Graduação"})
    matematica = d.operacao("", crud.inserir, "curso", {
        "nome": "Matemática", "grau": "Licenciatura Plena", "turno": "Matutino",
        "campus": "São Cristóvão", "nivel": "Graduação",
    })
    d.estado("Depois do insert", "curso", filtro_curso)
    d.operacao("updateOne do turno de Ciência de Dados", crud.atualizar, "curso", ciencia["_id"],
               {"turno": "Vespertino"})
    d.estado("Depois do update", "curso", filtro_curso)
    d.operacao("deleteOne do curso de Matemática", crud.excluir, "curso", matematica["_id"])
    d.estado("Depois do delete", "curso", filtro_curso)
    d.operacao("Restrição de domínio: turno fora do enum", crud.inserir, "curso",
               {"nome": "Física", "turno": "Integral", "campus": "São Cristóvão"})
    d.operacao("Restrição UNIQUE (nome, turno, campus, nivel)", crud.inserir, "curso", {
        "nome": "Ciência da Computação", "grau": "Bacharelado", "turno": "Vespertino",
        "campus": "São Cristóvão", "nivel": "Graduação",
    })

    filtro_vinculo = {"mat_estudante": {"$in": ESTUDANTES}}
    rel.secao("Coleção vinculo")
    d.estado("Estado inicial", "vinculo", filtro_vinculo)
    d.operacao("insertOne de dois vínculos", crud.inserir, "vinculo", {
        "mat_estudante": "E114", "curso": ciencia["_id"], "data_entrada": datetime(2025, 3, 10), "status": "Ativo",
    })
    segundo = d.operacao("", crud.inserir, "vinculo", {
        "mat_estudante": "E114", "curso": 1, "data_entrada": datetime(2024, 3, 11), "status": "Ativo",
    })
    d.estado("Depois do insert", "vinculo", filtro_vinculo)
    d.operacao("updateOne encerrando o vínculo antigo", crud.atualizar, "vinculo", segundo["_id"],
               {"status": "Cancelada", "data_saida": datetime(2025, 2, 28)})
    d.estado("Depois do update", "vinculo", filtro_vinculo)
    d.operacao("deleteOne do vínculo cancelado", crud.excluir, "vinculo", segundo["_id"])
    d.estado("Depois do delete", "vinculo", filtro_vinculo)
    d.operacao("Integridade referencial: curso inexistente", crud.inserir, "vinculo",
               {"mat_estudante": "E114", "curso": 999, "status": "Ativo"})
    d.operacao("Restrição de domínio: status fora do enum", crud.inserir, "vinculo",
               {"mat_estudante": "E114", "curso": ciencia["_id"], "status": "Trancado"})

    rel.secao("Ações referenciais (ON DELETE / ON UPDATE) implementadas na aplicação")
    rel.texto(
        "Criamos um usuário e um estudante temporários, matriculados em uma turma, para mostrar "
        "a propagação das ações definidas no script relacional."
    )
    d.operacao("Preparação", crud.inserir, "usuario", {"_id": "22222222216", "nome": "Edsger Dijkstra"})
    d.operacao("", crud.inserir, "estudante", {"_id": "E116", "cpf": "22222222216", "ano_ingresso": 2025})
    temporario = d.operacao("", crud.inserir, "vinculo",
                            {"mat_estudante": "E116", "curso": 2, "status": "Ativo"})
    matricula = {"mat_estudante": "E116", "id_turma": 23, "nota": 7.5}
    rel.codigo(f"db.cursa.insertOne({crud.json(matricula)})", "js")
    db.cursa.insert_one(matricula)
    d.operacao("ON UPDATE CASCADE: troca do cpf (chave) do usuário propaga para estudante.cpf",
               crud.atualizar, "usuario", "22222222216", {"_id": "22222222217"})
    d.estado("estudante depois da troca", "estudante", {"_id": "E116"})
    d.operacao("ON DELETE SET NULL em vinculo e ON DELETE CASCADE em cursa ao excluir o estudante",
               crud.excluir, "estudante", "E116")
    d.estado("vinculo depois da exclusão", "vinculo", {"_id": temporario["_id"]})
    d.estado("cursa depois da exclusão", "cursa", {"mat_estudante": "E116"})
    db.vinculo.delete_one({"_id": temporario["_id"]})
    db.usuario.delete_one({"_id": "22222222217"})

    rel.secao("Documentos que permanecem para a integração (Parte 3)")
    d.estado("usuario", "usuario", filtro_usuario)
    d.estado("estudante", "estudante", filtro_estudante)
    d.estado("curso", "curso", filtro_curso)
    d.estado("vinculo", "vinculo", filtro_vinculo)
    rel.salvar()
