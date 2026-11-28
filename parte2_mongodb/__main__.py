import argparse
import json
from pathlib import Path

from . import crud, demonstracao, menu
from .carga import migrar
from .conexao import banco, conectar
from .esquema import COLECOES

RAIZ = Path(__file__).resolve().parent.parent


def pares(nome, itens):
    dados = {}
    for item in itens or []:
        if "=" not in item:
            raise SystemExit(f"Use o formato campo=valor: {item}")
        campo, valor = item.split("=", 1)
        dados[campo] = crud.converter(nome, campo, valor)
    return dados


def exportar_esquema(arquivo):
    conteudo = {
        nome: {
            "validator": colecao.esquema(),
            "indices": [
                {"campos": list(i.campos), "nome": i.nome, "unico": i.unico, "parcial": i.parcial}
                for i in colecao.indices
            ],
        }
        for nome, colecao in COLECOES.items()
    }
    Path(arquivo).write_text(json.dumps(conteudo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Esquema salvo em {arquivo}")


def main():
    parser = argparse.ArgumentParser(prog="python -m parte2_mongodb", description="CRUD no MongoDB")
    sub = parser.add_subparsers(dest="comando")
    sub.add_parser("menu", help="menu interativo (padrão)")
    sub.add_parser("carga", help="recria as 16 coleções a partir do PostgreSQL")
    esquema = sub.add_parser("esquema", help="exporta validadores e índices em JSON")
    esquema.add_argument("--arquivo", default=str(RAIZ / "docs" / "mongodb_esquema.json"))
    demo = sub.add_parser("demo", help="executa todas as operações e mostra o efeito no banco")
    demo.add_argument("--relatorio", default=str(RAIZ / "docs" / "evidencias" / "parte2_crud_mongodb.md"))
    for nome in ("listar", "inserir", "atualizar", "excluir"):
        p = sub.add_parser(nome)
        p.add_argument("colecao", choices=crud.COLECOES_CRUD)
        if nome in ("atualizar", "excluir"):
            p.add_argument("--id", required=True, help="valor do _id")
        if nome in ("inserir", "atualizar"):
            p.add_argument("--dados", nargs="+", required=True, metavar="campo=valor")
    args = parser.parse_args()

    if args.comando == "esquema":
        exportar_esquema(args.arquivo)
        return

    with conectar() as cliente:
        db = banco(cliente)
        if args.comando in (None, "menu"):
            menu.iniciar(cliente, db)
        elif args.comando == "carga":
            from parte1_postgres.conexao import conectar as conectar_pg

            with conectar_pg() as conn:
                migrar(conn, db)
        elif args.comando == "demo":
            demonstracao.executar(cliente, db, args.relatorio)
        else:
            try:
                if args.comando == "listar":
                    documentos = crud.listar(db, args.colecao)
                elif args.comando == "inserir":
                    documentos = [crud.inserir(cliente, db, args.colecao, pares(args.colecao, args.dados))]
                else:
                    identificador = crud.converter(args.colecao, "_id", args.id)
                    if args.comando == "atualizar":
                        documentos = [crud.atualizar(cliente, db, args.colecao, identificador,
                                                     pares(args.colecao, args.dados))]
                    else:
                        documentos = [crud.excluir(cliente, db, args.colecao, identificador)]
                for documento in documentos:
                    print(crud.json(documento))
            except Exception as erro:
                raise SystemExit(f"Erro: {crud.mensagem_erro(erro)}")


if __name__ == "__main__":
    main()
