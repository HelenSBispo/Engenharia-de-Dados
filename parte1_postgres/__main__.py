import argparse
from pathlib import Path

from comum.exibicao import tabela_texto

from . import crud, demonstracao, menu
from .conexao import conectar
from .tabelas import TABELAS, converter

RAIZ = Path(__file__).resolve().parent.parent


def pares(tabela, itens):
    dados = {}
    for item in itens or []:
        if "=" not in item:
            raise SystemExit(f"Use o formato campo=valor: {item}")
        campo, valor = item.split("=", 1)
        dados[campo] = converter(tabela.coluna(campo), valor)
    return dados


def criar_banco(conn):
    for arquivo in ("01_universidade.sql", "02_ajustar_sequencias.sql"):
        conn.execute((RAIZ / "sql" / "relacional" / arquivo).read_text(encoding="utf-8"))
        print(f"Executado sql/relacional/{arquivo}")
    for linha in conn.execute(
        "SELECT table_name AS tabela FROM information_schema.tables "
        "WHERE table_schema = 'universidade' ORDER BY table_name"
    ):
        print(f"  universidade.{linha['tabela']}")


def main():
    parser = argparse.ArgumentParser(prog="python -m parte1_postgres", description="CRUD no PostgreSQL (AWS RDS)")
    sub = parser.add_subparsers(dest="comando")
    sub.add_parser("menu", help="menu interativo (padrão)")
    sub.add_parser("criar-banco", help="executa o script universidade e ajusta as sequências")
    demo = sub.add_parser("demo", help="executa todas as operações e mostra o efeito no banco")
    demo.add_argument("--relatorio", default=str(RAIZ / "docs" / "evidencias" / "parte1_crud_postgres.md"))
    for nome in ("listar", "inserir", "atualizar", "excluir"):
        p = sub.add_parser(nome)
        p.add_argument("tabela", choices=TABELAS)
        if nome == "listar":
            p.add_argument("--filtro", nargs="*", metavar="campo=valor")
        if nome in ("atualizar", "excluir"):
            p.add_argument("--chave", nargs="+", required=True, metavar="campo=valor")
        if nome in ("inserir", "atualizar"):
            p.add_argument("--dados", nargs="+", required=True, metavar="campo=valor")
    args = parser.parse_args()

    with conectar() as conn:
        if args.comando in (None, "menu"):
            menu.iniciar(conn)
            return
        if args.comando == "criar-banco":
            criar_banco(conn)
            return
        if args.comando == "demo":
            demonstracao.executar(conn, args.relatorio)
            return
        tabela = TABELAS[args.tabela]
        try:
            if args.comando == "listar":
                linhas = crud.listar(conn, args.tabela, pares(tabela, args.filtro))
            elif args.comando == "inserir":
                linhas = [crud.inserir(conn, args.tabela, pares(tabela, args.dados))]
            elif args.comando == "atualizar":
                linhas = [crud.atualizar(conn, args.tabela, pares(tabela, args.chave), pares(tabela, args.dados))]
            else:
                linhas = [crud.excluir(conn, args.tabela, pares(tabela, args.chave))]
            print(tabela_texto(linhas))
        except Exception as erro:
            raise SystemExit(f"Erro: {crud.mensagem_erro(erro)}")


if __name__ == "__main__":
    main()
