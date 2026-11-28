from datetime import datetime

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError, OperationFailure, WriteError

from .conexao import transacao
from .esquema import COLECOES
from .formato import documento as json
from .integridade import (
    ViolacaoIntegridade,
    aplicar_exclusao,
    propagar_alteracao,
    verificar_exclusao,
    verificar_referencias,
)

COLECOES_CRUD = ("usuario", "estudante", "vinculo", "curso")


class RegistroNaoEncontrado(Exception):
    pass


def _colecao(nome):
    if nome not in COLECOES_CRUD:
        raise ValueError(f"CRUD disponível apenas para: {', '.join(COLECOES_CRUD)}")
    return COLECOES[nome]


def _registrar(log, texto):
    if log is not None:
        log.append(texto)


def proximo_id(db, nome, sessao=None, log=None):
    _registrar(log, f'db.contadores.findOneAndUpdate({{"_id": "{nome}"}}, {{"$inc": {{"valor": 1}}}})')
    contador = db.contadores.find_one_and_update(
        {"_id": nome},
        {"$inc": {"valor": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
        session=sessao,
    )
    return contador["valor"]


def listar(db, nome, filtro=None, log=None):
    _colecao(nome)
    filtro = filtro or {}
    _registrar(log, f"db.{nome}.find({json(filtro)}).sort({{_id: 1}})")
    return list(db[nome].find(filtro).sort("_id", 1))


def buscar(db, nome, identificador, log=None):
    linhas = listar(db, nome, {"_id": identificador}, log)
    return linhas[0] if linhas else None


def inserir(cliente, db, nome, dados, log=None):
    colecao = _colecao(nome)
    documento = {campo: dados.get(campo) for campo in colecao.campos}
    desconhecidos = set(dados) - set(colecao.campos)
    if desconhecidos:
        raise ValueError(f"Campos inexistentes em {nome}: {', '.join(sorted(desconhecidos))}")
    with transacao(cliente) as sessao:
        if documento["_id"] is None and colecao.sequencia:
            documento["_id"] = proximo_id(db, nome, sessao, log)
        verificar_referencias(db, nome, documento, sessao, log)
        _registrar(log, f"db.{nome}.insertOne({json(documento)})")
        db[nome].insert_one(documento, session=sessao)
    return documento


def atualizar(cliente, db, nome, identificador, alteracoes, log=None):
    colecao = _colecao(nome)
    desconhecidos = set(alteracoes) - set(colecao.campos)
    if desconhecidos:
        raise ValueError(f"Campos inexistentes em {nome}: {', '.join(sorted(desconhecidos))}")
    if not alteracoes:
        raise ValueError("Nenhuma alteração informada")
    with transacao(cliente) as sessao:
        atual = db[nome].find_one({"_id": identificador}, session=sessao)
        if atual is None:
            raise RegistroNaoEncontrado(f"Nenhum documento em {nome} com _id {identificador!r}")
        novo = {**atual, **alteracoes}
        verificar_referencias(db, nome, novo, sessao, log)
        if novo["_id"] == atual["_id"]:
            _registrar(log, f"db.{nome}.updateOne({json({'_id': identificador})}, {json({'$set': alteracoes})})")
            db[nome].update_one({"_id": identificador}, {"$set": alteracoes}, session=sessao)
            return novo
        _registrar(log, f"db.{nome}.deleteOne({json({'_id': identificador})})")
        db[nome].delete_one({"_id": identificador}, session=sessao)
        try:
            _registrar(log, f"db.{nome}.insertOne({json(novo)})")
            db[nome].insert_one(novo, session=sessao)
        except Exception:
            if sessao is None:
                db[nome].insert_one(atual)
            raise
        propagar_alteracao(db, nome, atual, novo, sessao, log)
    return novo


def excluir(cliente, db, nome, identificador, log=None):
    _colecao(nome)
    with transacao(cliente) as sessao:
        atual = db[nome].find_one({"_id": identificador}, session=sessao)
        if atual is None:
            raise RegistroNaoEncontrado(f"Nenhum documento em {nome} com _id {identificador!r}")
        verificar_exclusao(db, nome, atual, sessao)
        aplicar_exclusao(db, nome, atual, sessao, log)
        _registrar(log, f"db.{nome}.deleteOne({json({'_id': identificador})})")
        db[nome].delete_one({"_id": identificador}, session=sessao)
    return atual


def _motivos(info, campo=None):
    if isinstance(info, dict):
        campo = info.get("propertyName", campo)
        if "missingProperties" in info:
            yield f"campos obrigatórios ausentes: {', '.join(info['missingProperties'])}"
        if "reason" in info:
            valor = f" (valor: {info['consideredValue']!r})" if "consideredValue" in info else ""
            yield f"{campo or 'documento'}: {info['reason']}{valor}"
        for valor in info.values():
            yield from _motivos(valor, campo)
    elif isinstance(info, list):
        for valor in info:
            yield from _motivos(valor, campo)


def mensagem_erro(erro):
    if isinstance(erro, DuplicateKeyError):
        detalhes = erro.details or {}
        if "keyValue" in detalhes:
            return f"chave duplicada no índice único {detalhes.get('keyPattern')}: {detalhes['keyValue']}"
        return f"chave duplicada: {erro}"
    if isinstance(erro, (WriteError, OperationFailure)) and erro.code == 121:
        motivos = list(dict.fromkeys(_motivos((erro.details or {}).get("errInfo", {}))))
        return "documento rejeitado pelo validador $jsonSchema: " + ("; ".join(motivos) or str(erro))
    if isinstance(erro, ViolacaoIntegridade):
        return f"violação de integridade referencial: {erro}"
    return str(erro)


def converter(nome_colecao, campo, texto):
    regra = COLECOES[nome_colecao].campos.get(campo)
    if regra is None:
        raise ValueError(f"A coleção {nome_colecao} não possui o campo {campo}")
    texto = texto.strip()
    if texto == "" or texto.upper() == "NULL":
        return None
    tipos = regra["bsonType"]
    tipos = set(tipos if isinstance(tipos, list) else [tipos])
    if "array" in tipos:
        return [parte.strip() for parte in texto.split(",") if parte.strip()]
    if "date" in tipos:
        formato = "%d/%m/%Y" if "/" in texto else "%Y-%m-%d"
        return datetime.strptime(texto, formato)
    if "int" in tipos:
        return int(texto)
    if "number" in tipos:
        return float(texto.replace(",", "."))
    return texto
