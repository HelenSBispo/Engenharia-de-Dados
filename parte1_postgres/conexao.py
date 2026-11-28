import psycopg
from psycopg.rows import dict_row

from comum.config import variavel


def conectar():
    return psycopg.connect(
        host=variavel("PG_HOST"),
        port=variavel("PG_PORT", "5432"),
        dbname=variavel("PG_DATABASE", "universidade"),
        user=variavel("PG_USER"),
        password=variavel("PG_PASSWORD"),
        sslmode=variavel("PG_SSLMODE", "prefer"),
        row_factory=dict_row,
        autocommit=True,
        connect_timeout=15,
    )
