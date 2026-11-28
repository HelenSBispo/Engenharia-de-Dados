import psycopg
from psycopg import sql

from .tabelas import TABELAS

ESQUEMA = "universidade"


class RegistroNaoEncontrado(Exception):
    pass


def _tabela(nome):
    if nome not in TABELAS:
        raise ValueError(f"CRUD disponível apenas para: {', '.join(TABELAS)}")
    return TABELAS[nome]


def _conferir_colunas(tabela, dados):
    for nome in dados:
        tabela.coluna(nome)


def _conferir_chave(tabela, chave):
    if set(chave) != set(tabela.chave):
        raise ValueError(f"Informe a chave completa de {tabela.nome}: {', '.join(tabela.chave)}")


def _where(chave):
    condicoes = sql.SQL(" AND ").join(sql.SQL("{} = %s").format(sql.Identifier(c)) for c in chave)
    return condicoes, list(chave.values())


def _executar(conn, consulta, parametros, log):
    if log is not None:
        log.append(psycopg.ClientCursor(conn).mogrify(consulta, parametros))
    return conn.execute(consulta, parametros)


def listar(conn, nome, filtro=None, log=None):
    tabela = _tabela(nome)
    consulta = sql.SQL("SELECT * FROM {}").format(sql.Identifier(ESQUEMA, tabela.nome))
    parametros = []
    if filtro:
        _conferir_colunas(tabela, filtro)
        condicoes, parametros = _where(filtro)
        consulta += sql.SQL(" WHERE ") + condicoes
    consulta += sql.SQL(" ORDER BY ") + sql.SQL(", ").join(map(sql.Identifier, tabela.chave))
    return _executar(conn, consulta, parametros, log).fetchall()


def buscar(conn, nome, chave, log=None):
    _conferir_chave(_tabela(nome), chave)
    linhas = listar(conn, nome, chave, log)
    return linhas[0] if linhas else None


def inserir(conn, nome, dados, log=None):
    tabela = _tabela(nome)
    _conferir_colunas(tabela, dados)
    colunas = list(dados)
    consulta = sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING *").format(
        sql.Identifier(ESQUEMA, tabela.nome),
        sql.SQL(", ").join(map(sql.Identifier, colunas)),
        sql.SQL(", ").join(sql.Placeholder() * len(colunas)),
    )
    with conn.transaction():
        return _executar(conn, consulta, list(dados.values()), log).fetchone()


def atualizar(conn, nome, chave, alteracoes, log=None):
    tabela = _tabela(nome)
    _conferir_chave(tabela, chave)
    _conferir_colunas(tabela, alteracoes)
    if not alteracoes:
        raise ValueError("Nenhuma alteração informada")
    atribuicoes = sql.SQL(", ").join(sql.SQL("{} = %s").format(sql.Identifier(c)) for c in alteracoes)
    condicoes, parametros = _where(chave)
    consulta = sql.SQL("UPDATE {} SET {} WHERE {} RETURNING *").format(
        sql.Identifier(ESQUEMA, tabela.nome), atribuicoes, condicoes
    )
    with conn.transaction():
        linha = _executar(conn, consulta, list(alteracoes.values()) + parametros, log).fetchone()
    if linha is None:
        raise RegistroNaoEncontrado(f"Nenhum registro de {nome} com {chave}")
    return linha


def excluir(conn, nome, chave, log=None):
    tabela = _tabela(nome)
    _conferir_chave(tabela, chave)
    condicoes, parametros = _where(chave)
    consulta = sql.SQL("DELETE FROM {} WHERE {} RETURNING *").format(
        sql.Identifier(ESQUEMA, tabela.nome), condicoes
    )
    with conn.transaction():
        linha = _executar(conn, consulta, parametros, log).fetchone()
    if linha is None:
        raise RegistroNaoEncontrado(f"Nenhum registro de {nome} com {chave}")
    return linha


def mensagem_erro(erro):
    if isinstance(erro, psycopg.Error) and erro.diag.message_primary:
        detalhe = f" ({erro.diag.message_detail})" if erro.diag.message_detail else ""
        return f"{erro.diag.message_primary}{detalhe}"
    return str(erro)
