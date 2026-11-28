from datetime import date, datetime
from decimal import Decimal


def formatar_valor(valor):
    if valor is None:
        return "NULL"
    if isinstance(valor, datetime):
        return valor.date().isoformat() if valor.time() == datetime.min.time() else valor.isoformat(sep=" ")
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return format(valor.normalize(), "f") if valor == valor.to_integral() else str(valor)
    if isinstance(valor, (list, tuple)):
        return "{" + ", ".join(formatar_valor(v) for v in valor) + "}"
    return str(valor)


def tabela_texto(linhas, colunas=None):
    if not linhas:
        return "(nenhum registro)"
    colunas = colunas or list(linhas[0].keys())
    celulas = [[formatar_valor(linha.get(c)) for c in colunas] for linha in linhas]
    larguras = [max(len(c), *(len(l[i]) for l in celulas)) for i, c in enumerate(colunas)]
    sep = "+" + "+".join("-" * (w + 2) for w in larguras) + "+"
    cab = "| " + " | ".join(c.ljust(w) for c, w in zip(colunas, larguras)) + " |"
    corpo = ["| " + " | ".join(v.ljust(w) for v, w in zip(l, larguras)) + " |" for l in celulas]
    return "\n".join([sep, cab, sep, *corpo, sep])


def tabela_markdown(linhas, colunas=None):
    if not linhas:
        return "_(nenhum registro)_"
    colunas = colunas or list(linhas[0].keys())
    cab = "| " + " | ".join(colunas) + " |"
    sep = "|" + "|".join("---" for _ in colunas) + "|"
    corpo = [
        "| " + " | ".join(formatar_valor(l.get(c)).replace("|", "\\|") for c in colunas) + " |"
        for l in linhas
    ]
    return "\n".join([cab, sep, *corpo])
