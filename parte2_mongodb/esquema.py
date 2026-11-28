from dataclasses import dataclass, field

FORMACOES = ["Graduação", "Especialização", "Mestrado", "Doutorado"]
JORNADAS = ["20h", "40h", "DE"]
GRAUS = ["Bacharelado", "Licenciatura Plena"]
NIVEIS = ["Graduação", "Mestrado", "Doutorado", "Lato"]
TURNOS = ["Matutino", "Vespertino", "Noturno", "Turno Indefinido"]
STATUS_ESTUDANTE = ["Ativo", "Cancelada", "Formando", "Graduado"]

INTEIRO = ["int", "long"]
CPF = r"^[0-9]{1,13}$"


def _tipos(tipos, nulo):
    tipos = list(tipos) if isinstance(tipos, list) else [tipos]
    tipos = tipos + ["null"] if nulo else tipos
    return tipos[0] if len(tipos) == 1 else tipos


def texto(tamanho=None, nulo=True, padrao=None):
    regra = {"bsonType": _tipos("string", nulo)}
    if tamanho:
        regra["maxLength"] = tamanho
    if padrao:
        regra["pattern"] = padrao
    return regra


def enum(valores, nulo=True):
    return {"bsonType": _tipos("string", nulo), "enum": valores + ([None] if nulo else [])}


def inteiro(nulo=True, minimo=None, maximo=None):
    regra = {"bsonType": _tipos(INTEIRO, nulo)}
    if minimo is not None:
        regra["minimum"] = minimo
    if maximo is not None:
        regra["maximum"] = maximo
    return regra


def numero(nulo=True, maior_que=None):
    regra = {"bsonType": _tipos("number", nulo)}
    if maior_que is not None:
        regra.update({"minimum": maior_que, "exclusiveMinimum": True})
    return regra


def data(nulo=True):
    return {"bsonType": _tipos("date", nulo)}


def lista_texto():
    return {"bsonType": ["array", "null"], "items": {"bsonType": "string"}}


OBJECT_ID = {"bsonType": "objectId"}


@dataclass(frozen=True)
class Indice:
    campos: tuple
    nome: str
    unico: bool = False
    parcial: dict = None


@dataclass(frozen=True)
class Colecao:
    nome: str
    campos: dict
    obrigatorios: tuple
    chave_relacional: tuple
    indices: tuple = field(default_factory=tuple)
    sequencia: bool = False

    @property
    def chave_em_id(self):
        return len(self.chave_relacional) == 1

    def esquema(self):
        return {
            "$jsonSchema": {
                "bsonType": "object",
                "required": list(self.obrigatorios),
                "additionalProperties": False,
                "properties": self.campos,
            }
        }


def _so_texto(campo):
    return {campo: {"$type": "string"}}


COLECOES = {
    c.nome: c
    for c in [
        Colecao(
            "usuario",
            {
                "_id": texto(13, nulo=False, padrao=CPF),
                "nome": texto(100, nulo=False),
                "data_nascimento": data(),
                "email": lista_texto(),
                "telefone": lista_texto(),
                "login": texto(45),
                "senha": texto(32),
            },
            ("_id", "nome"),
            ("cpf",),
            (Indice(("login",), "uq_usuario_login", unico=True, parcial=_so_texto("login")),),
        ),
        Colecao(
            "professor",
            {
                "_id": texto(7, nulo=False),
                "cpf": texto(13, padrao=CPF),
                "departamento": texto(5),
                "formacao": enum(FORMACOES),
                "data_admissao": data(),
                "tipo_jornada_trabalho": enum(JORNADAS),
                "salario": numero(),
            },
            ("_id",),
            ("mat_professor",),
            (
                Indice(("cpf",), "uq_professor_cpf", unico=True, parcial=_so_texto("cpf")),
                Indice(("departamento",), "ix_professor_departamento"),
            ),
        ),
        Colecao(
            "departamento",
            {
                "_id": texto(5, nulo=False),
                "nome": texto(50, nulo=False),
                "chefe": texto(7),
                "orcamento": numero(maior_que=0),
                "comissal": numero(),
            },
            ("_id", "nome"),
            ("cod_depto",),
            (Indice(("chefe",), "ix_departamento_chefe"),),
        ),
        Colecao(
            "curso",
            {
                "_id": inteiro(nulo=False),
                "nome": texto(100, nulo=False),
                "grau": enum(GRAUS),
                "turno": enum(TURNOS, nulo=False),
                "campus": texto(100),
                "nivel": enum(NIVEIS),
            },
            ("_id", "nome", "turno"),
            ("idcurso",),
            (Indice(("nome", "turno", "campus", "nivel"), "uq_curso", unico=True),),
            sequencia=True,
        ),
        Colecao(
            "estudante",
            {
                "_id": texto(7, nulo=False),
                "cpf": texto(13, padrao=CPF),
                "mc": inteiro(minimo=-99, maximo=99),
                "ano_ingresso": inteiro(),
            },
            ("_id",),
            ("mat_estudante",),
            (Indice(("cpf",), "uq_estudante_cpf", unico=True, parcial=_so_texto("cpf")),),
        ),
        Colecao(
            "vinculo",
            {
                "_id": inteiro(nulo=False),
                "mat_estudante": texto(7),
                "curso": inteiro(),
                "data_entrada": data(),
                "status": enum(STATUS_ESTUDANTE),
                "data_saida": data(),
            },
            ("_id",),
            ("idvinculo",),
            (
                Indice(("mat_estudante",), "ix_vinculo_estudante"),
                Indice(("curso",), "ix_vinculo_curso"),
            ),
            sequencia=True,
        ),
        Colecao(
            "projeto",
            {"_id": inteiro(nulo=False), "descricao": texto()},
            ("_id",),
            ("id_projeto",),
        ),
        Colecao(
            "plano",
            {
                "_id": OBJECT_ID,
                "id_projeto": inteiro(),
                "mat_professor": texto(7),
                "mat_estudante": texto(7, nulo=False),
                "ano": inteiro(nulo=False),
            },
            ("_id", "mat_estudante", "ano"),
            ("mat_estudante", "ano"),
            (Indice(("mat_estudante", "ano"), "pk_plano", unico=True),),
        ),
        Colecao(
            "disciplina",
            {
                "_id": texto(8, nulo=False),
                "nome": texto(40, nulo=False),
                "pre_req": texto(8),
                "creditos": inteiro(minimo=1, maximo=11),
                "depto_responsavel": texto(5),
            },
            ("_id", "nome"),
            ("cod_disc",),
            (Indice(("depto_responsavel",), "ix_disciplina_departamento"),),
        ),
        Colecao(
            "semestre",
            {
                "_id": OBJECT_ID,
                "ano": inteiro(nulo=False),
                "semestre": inteiro(nulo=False),
                "data_inicio": data(),
                "data_fom": data(),
            },
            ("_id", "ano", "semestre"),
            ("ano", "semestre"),
            (Indice(("ano", "semestre"), "pk_semestre", unico=True),),
        ),
        Colecao(
            "sala",
            {"_id": inteiro(nulo=False), "descricao": texto()},
            ("_id",),
            ("id_sala",),
            sequencia=True,
        ),
        Colecao(
            "horario",
            {"_id": inteiro(nulo=False), "dia": texto(15, nulo=False), "slot": inteiro(nulo=False)},
            ("_id", "dia", "slot"),
            ("id_horario",),
            sequencia=True,
        ),
        Colecao(
            "turma",
            {
                "_id": inteiro(nulo=False),
                "cod_disc": texto(8, nulo=False),
                "numero": inteiro(),
                "ano": inteiro(),
                "semestre": inteiro(),
            },
            ("_id", "cod_disc"),
            ("id_turma",),
            (
                Indice(("cod_disc", "numero", "semestre", "ano"), "uq_turma", unico=True),
                Indice(("ano", "semestre"), "ix_turma_semestre"),
            ),
            sequencia=True,
        ),
        Colecao(
            "leciona",
            {"_id": OBJECT_ID, "id_turma": inteiro(nulo=False), "mat_professor": texto(7, nulo=False)},
            ("_id", "id_turma", "mat_professor"),
            ("id_turma", "mat_professor"),
            (
                Indice(("id_turma", "mat_professor"), "pk_leciona", unico=True),
                Indice(("mat_professor",), "ix_leciona_professor"),
            ),
        ),
        Colecao(
            "alocacao",
            {
                "_id": OBJECT_ID,
                "id_turma": inteiro(nulo=False),
                "id_horario": inteiro(nulo=False),
                "id_sala": inteiro(),
            },
            ("_id", "id_turma", "id_horario"),
            ("id_turma", "id_horario"),
            (
                Indice(("id_turma", "id_horario"), "pk_alocacao", unico=True),
                Indice(("id_horario", "id_sala"), "uq_alocacao", unico=True),
            ),
        ),
        Colecao(
            "cursa",
            {
                "_id": OBJECT_ID,
                "mat_estudante": texto(7, nulo=False),
                "id_turma": inteiro(nulo=False),
                "nota": numero(),
            },
            ("_id", "mat_estudante", "id_turma"),
            ("mat_estudante", "id_turma"),
            (
                Indice(("mat_estudante", "id_turma"), "pk_cursa", unico=True),
                Indice(("id_turma",), "ix_cursa_turma"),
            ),
        ),
    ]
}


def criar_colecao(db, colecao):
    db.create_collection(
        colecao.nome,
        validator=colecao.esquema(),
        validationLevel="strict",
        validationAction="error",
    )
    for indice in colecao.indices:
        opcoes = {"name": indice.nome, "unique": indice.unico}
        if indice.parcial:
            opcoes["partialFilterExpression"] = indice.parcial
        db[colecao.nome].create_index([(c, 1) for c in indice.campos], **opcoes)
