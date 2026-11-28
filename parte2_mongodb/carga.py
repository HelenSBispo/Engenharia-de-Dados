from datetime import date, datetime, time
from decimal import Decimal

from .esquema import COLECOES, criar_colecao


def _valor(campo, valor):
    if isinstance(valor, Decimal):
        if campo == "cpf":
            return str(int(valor))
        if campo == "mc":
            return int(valor)
        return float(valor)
    if isinstance(valor, date) and not isinstance(valor, datetime):
        return datetime.combine(valor, time.min)
    return valor


def para_documento(colecao, linha):
    documento = {campo: _valor(campo, valor) for campo, valor in linha.items()}
    if colecao.chave_em_id:
        documento = {"_id": documento.pop(colecao.chave_relacional[0]), **documento}
    return documento


def migrar(conn_pg, db, saida=print):
    saida("Coleção        Linhas PostgreSQL  Documentos MongoDB")
    for colecao in COLECOES.values():
        linhas = conn_pg.execute(f"SELECT * FROM universidade.{colecao.nome}").fetchall()
        db.drop_collection(colecao.nome)
        criar_colecao(db, colecao)
        documentos = [para_documento(colecao, linha) for linha in linhas]
        if documentos:
            db[colecao.nome].insert_many(documentos)
        saida(f"{colecao.nome:<14} {len(linhas):>17}  {db[colecao.nome].count_documents({}):>18}")
    db.drop_collection("contadores")
    for colecao in COLECOES.values():
        if colecao.sequencia:
            ultimo = db[colecao.nome].find_one(sort=[("_id", -1)])
            db.contadores.insert_one({"_id": colecao.nome, "valor": ultimo["_id"] if ultimo else 0})
    saida("Contadores das sequências: " + ", ".join(f"{c['_id']}={c['valor']}" for c in db.contadores.find()))
