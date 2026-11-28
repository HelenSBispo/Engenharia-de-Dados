from dataclasses import dataclass

from .esquema import COLECOES
from .formato import documento as json

CASCADE = "CASCADE"
SET_NULL = "SET NULL"
NO_ACTION = "NO ACTION"


class ViolacaoIntegridade(Exception):
    pass


@dataclass(frozen=True)
class Referencia:
    nome: str
    origem: str
    campos: tuple
    destino: str
    campos_destino: tuple
    ao_excluir: str
    ao_atualizar: str = CASCADE


REFERENCIAS = [
    Referencia("fk_usuario", "professor", ("cpf",), "usuario", ("_id",), SET_NULL),
    Referencia("fk_alocacao", "professor", ("departamento",), "departamento", ("_id",), SET_NULL),
    Referencia("fk_chefia", "departamento", ("chefe",), "professor", ("_id",), SET_NULL),
    Referencia("fk_usuario", "estudante", ("cpf",), "usuario", ("_id",), SET_NULL),
    Referencia("fk_curso", "vinculo", ("curso",), "curso", ("_id",), SET_NULL),
    Referencia("fk_estudante", "vinculo", ("mat_estudante",), "estudante", ("_id",), SET_NULL),
    Referencia("fk_projeto", "plano", ("id_projeto",), "projeto", ("_id",), CASCADE),
    Referencia("fk_professor", "plano", ("mat_professor",), "professor", ("_id",), SET_NULL),
    Referencia("fk_mat_estudante", "plano", ("mat_estudante",), "estudante", ("_id",), SET_NULL),
    Referencia("fk_pre_req", "disciplina", ("pre_req",), "disciplina", ("_id",), SET_NULL),
    Referencia("fk_responsavel", "disciplina", ("depto_responsavel",), "departamento", ("_id",), SET_NULL),
    Referencia("fk_disciplina", "turma", ("cod_disc",), "disciplina", ("_id",), CASCADE),
    Referencia("fk_semestre", "turma", ("ano", "semestre"), "semestre", ("ano", "semestre"), NO_ACTION),
    Referencia("fk_turma", "leciona", ("id_turma",), "turma", ("_id",), CASCADE),
    Referencia("fk_professor", "leciona", ("mat_professor",), "professor", ("_id",), CASCADE),
    Referencia("fk_turma", "cursa", ("id_turma",), "turma", ("_id",), CASCADE),
    Referencia("fk_estudante", "cursa", ("mat_estudante",), "estudante", ("_id",), CASCADE),
]


def _filtro(campos, valores):
    return dict(zip(campos, valores))


def verificar_referencias(db, colecao, documento, sessao=None, log=None):
    for ref in REFERENCIAS:
        if ref.origem != colecao:
            continue
        valores = [documento.get(c) for c in ref.campos]
        if any(v is None for v in valores):
            continue
        filtro = _filtro(ref.campos_destino, valores)
        if log is not None:
            log.append(f"db.{ref.destino}.findOne({json(filtro)})")
        if db[ref.destino].find_one(filtro, {"_id": 1}, session=sessao) is None:
            raise ViolacaoIntegridade(
                f"{ref.nome}: {colecao}{list(ref.campos)} = {valores} não existe em {ref.destino}"
            )


def _dependentes(db, ref, documento, sessao):
    filtro = _filtro(ref.campos, [documento.get(c) for c in ref.campos_destino])
    return filtro, list(db[ref.origem].find(filtro, session=sessao))


def verificar_exclusao(db, colecao, documento, sessao=None):
    for ref in REFERENCIAS:
        if ref.destino != colecao:
            continue
        _, dependentes = _dependentes(db, ref, documento, sessao)
        if not dependentes:
            continue
        if ref.ao_excluir == NO_ACTION:
            raise ViolacaoIntegridade(
                f"{ref.nome}: existem {len(dependentes)} documento(s) em {ref.origem} referenciando este registro"
            )
        if ref.ao_excluir == SET_NULL and set(COLECOES[ref.origem].obrigatorios) & set(ref.campos):
            raise ViolacaoIntegridade(
                f"{ref.nome}: SET NULL não é possível porque {ref.origem}{list(ref.campos)} é obrigatório"
            )
        if ref.ao_excluir == CASCADE:
            for dependente in dependentes:
                verificar_exclusao(db, ref.origem, dependente, sessao)


def aplicar_exclusao(db, colecao, documento, sessao=None, log=None):
    for ref in REFERENCIAS:
        if ref.destino != colecao:
            continue
        filtro, dependentes = _dependentes(db, ref, documento, sessao)
        if not dependentes:
            continue
        if ref.ao_excluir == CASCADE:
            for dependente in dependentes:
                aplicar_exclusao(db, ref.origem, dependente, sessao, log)
            if log is not None:
                log.append(f"db.{ref.origem}.deleteMany({json(filtro)})")
            db[ref.origem].delete_many(filtro, session=sessao)
        else:
            novos = {c: None for c in ref.campos}
            if log is not None:
                log.append(f"db.{ref.origem}.updateMany({json(filtro)}, {json({'$set': novos})})")
            db[ref.origem].update_many(filtro, {"$set": novos}, session=sessao)


def propagar_alteracao(db, colecao, antigo, novo, sessao=None, log=None):
    for ref in REFERENCIAS:
        if ref.destino != colecao:
            continue
        valores_antigos = [antigo.get(c) for c in ref.campos_destino]
        valores_novos = [novo.get(c) for c in ref.campos_destino]
        if valores_antigos == valores_novos:
            continue
        filtro = _filtro(ref.campos, valores_antigos)
        if not db[ref.origem].count_documents(filtro, session=sessao):
            continue
        if ref.ao_atualizar != CASCADE:
            raise ViolacaoIntegridade(f"{ref.nome}: registro referenciado em {ref.origem}")
        novos = _filtro(ref.campos, valores_novos)
        if log is not None:
            log.append(f"db.{ref.origem}.updateMany({json(filtro)}, {json({'$set': novos})})")
        db[ref.origem].update_many(filtro, {"$set": novos}, session=sessao)
