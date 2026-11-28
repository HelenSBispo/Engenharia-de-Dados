from comum.exibicao import tabela_texto

from . import crud
from .tabelas import TABELAS, converter

OPERACOES = ("Listar", "Buscar pela chave", "Inserir", "Atualizar", "Excluir")


def escolher(titulo, opcoes):
    print(f"\n{titulo}")
    for i, opcao in enumerate(opcoes, 1):
        print(f"  {i}. {opcao}")
    print("  0. Voltar")
    while True:
        resposta = input("> ").strip()
        if resposta == "0":
            return None
        if resposta.isdigit() and 1 <= int(resposta) <= len(opcoes):
            return opcoes[int(resposta) - 1]
        print("Opção inválida.")


def ler_campo(coluna, opcional=False):
    dica = f" [{'/'.join(coluna.opcoes)}]" if coluna.opcoes else ""
    if coluna.tipo == "lista":
        dica = " (separe por vírgula)"
    elif coluna.tipo == "data":
        dica = " (dd/mm/aaaa)"
    while True:
        texto = input(f"{coluna.nome}{dica}{' (enter mantém)' if opcional else ''}: ")
        if opcional and texto == "":
            return ...
        try:
            return converter(coluna, texto)
        except ValueError as erro:
            print(erro)


def ler_chave(tabela):
    return {nome: ler_campo(tabela.coluna(nome)) for nome in tabela.chave}


def executar(conn, nome, operacao):
    tabela = TABELAS[nome]
    if operacao == "Listar":
        print(tabela_texto(crud.listar(conn, nome)))
    elif operacao == "Buscar pela chave":
        linha = crud.buscar(conn, nome, ler_chave(tabela))
        print(tabela_texto([linha] if linha else []))
    elif operacao == "Inserir":
        dados = {}
        for coluna in tabela.colunas:
            if coluna.gerada:
                continue
            valor = ler_campo(coluna)
            if valor is not None:
                dados[coluna.nome] = valor
        print(tabela_texto([crud.inserir(conn, nome, dados)]))
    elif operacao == "Atualizar":
        chave = ler_chave(tabela)
        if crud.buscar(conn, nome, chave) is None:
            print("Registro não encontrado.")
            return
        print("Informe os novos valores (NULL para limpar o campo):")
        alteracoes = {}
        for coluna in tabela.colunas:
            if coluna.gerada:
                continue
            valor = ler_campo(coluna, opcional=True)
            if valor is not ...:
                alteracoes[coluna.nome] = valor
        print(tabela_texto([crud.atualizar(conn, nome, chave, alteracoes)]))
    elif operacao == "Excluir":
        linha = crud.excluir(conn, nome, ler_chave(tabela))
        print("Registro excluído:")
        print(tabela_texto([linha]))


def iniciar(conn):
    while True:
        nome = escolher("Tabela", list(TABELAS))
        if nome is None:
            return
        while True:
            operacao = escolher(f"Operação em {nome}", list(OPERACOES))
            if operacao is None:
                break
            try:
                executar(conn, nome, operacao)
            except Exception as erro:
                print(f"Erro: {crud.mensagem_erro(erro)}")
