from . import crud
from .esquema import COLECOES

OPERACOES = ("Listar", "Buscar pelo _id", "Inserir", "Atualizar", "Excluir")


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


def rotulo(nome, campo):
    colecao = COLECOES[nome]
    regra = colecao.campos[campo]
    texto = campo
    if campo == "_id" and colecao.chave_em_id:
        texto = f"_id ({colecao.chave_relacional[0]})"
    if "enum" in regra:
        texto += f" [{'/'.join(v for v in regra['enum'] if v)}]"
    elif "array" in str(regra["bsonType"]):
        texto += " (separe por vírgula)"
    elif "date" in str(regra["bsonType"]):
        texto += " (dd/mm/aaaa)"
    return texto


def ler(nome, campo, opcional=False):
    while True:
        texto = input(f"{rotulo(nome, campo)}{' (enter mantém)' if opcional else ''}: ")
        if opcional and texto == "":
            return ...
        try:
            return crud.converter(nome, campo, texto)
        except ValueError as erro:
            print(erro)


def mostrar(documentos):
    if not documentos:
        print("(nenhum documento)")
    for documento in documentos:
        print(crud.json(documento))


def executar(cliente, db, nome, operacao):
    colecao = COLECOES[nome]
    if operacao == "Listar":
        mostrar(crud.listar(db, nome))
    elif operacao == "Buscar pelo _id":
        documento = crud.buscar(db, nome, ler(nome, "_id"))
        mostrar([documento] if documento else [])
    elif operacao == "Inserir":
        if colecao.sequencia:
            print("Deixe _id vazio para usar o próximo valor da sequência.")
        dados = {campo: ler(nome, campo) for campo in colecao.campos}
        mostrar([crud.inserir(cliente, db, nome, dados)])
    elif operacao == "Atualizar":
        identificador = ler(nome, "_id")
        if crud.buscar(db, nome, identificador) is None:
            print("Documento não encontrado.")
            return
        print("Informe os novos valores (NULL para limpar o campo):")
        alteracoes = {}
        for campo in colecao.campos:
            valor = ler(nome, campo, opcional=True)
            if valor is not ...:
                alteracoes[campo] = valor
        mostrar([crud.atualizar(cliente, db, nome, identificador, alteracoes)])
    elif operacao == "Excluir":
        print("Documento excluído:")
        mostrar([crud.excluir(cliente, db, nome, ler(nome, "_id"))])


def iniciar(cliente, db):
    while True:
        nome = escolher("Coleção", list(crud.COLECOES_CRUD))
        if nome is None:
            return
        while True:
            operacao = escolher(f"Operação em {nome}", list(OPERACOES))
            if operacao is None:
                break
            try:
                executar(cliente, db, nome, operacao)
            except Exception as erro:
                print(f"Erro: {crud.mensagem_erro(erro)}")
