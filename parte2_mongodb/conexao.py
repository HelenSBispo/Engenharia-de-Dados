from contextlib import contextmanager

from pymongo import MongoClient

from comum.config import variavel


def conectar():
    return MongoClient(variavel("MONGO_URI"), serverSelectionTimeoutMS=15000, tz_aware=False)


def banco(cliente):
    return cliente[variavel("MONGO_DB", "universidade")]


def suporta_transacao(cliente):
    try:
        cliente.admin.command("ping")
        tipo = cliente.topology_description.topology_type_name
    except AttributeError:
        return False
    return tipo in ("ReplicaSetWithPrimary", "Sharded")


@contextmanager
def transacao(cliente):
    if not suporta_transacao(cliente):
        yield None
        return
    with cliente.start_session() as sessao:
        with sessao.start_transaction():
            yield sessao
