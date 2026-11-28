import os

from dotenv import load_dotenv

load_dotenv()


def variavel(nome, padrao=None):
    valor = os.getenv(nome, padrao)
    if valor in (None, ""):
        raise SystemExit(f"Variável {nome} não configurada. Copie .env.example para .env e preencha.")
    return valor
