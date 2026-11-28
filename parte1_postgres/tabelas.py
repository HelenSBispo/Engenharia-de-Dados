from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class Coluna:
    nome: str
    tipo: str = "texto"
    obrigatoria: bool = False
    gerada: bool = False
    opcoes: tuple = ()


@dataclass(frozen=True)
class Tabela:
    nome: str
    chave: tuple
    colunas: tuple

    def coluna(self, nome):
        for c in self.colunas:
            if c.nome == nome:
                return c
        raise ValueError(f"A tabela {self.nome} não possui a coluna {nome}")


FORMACOES = ("Graduação", "Especialização", "Mestrado", "Doutorado")
JORNADAS = ("20h", "40h", "DE")

TABELAS = {
    "usuario": Tabela(
        "usuario",
        ("cpf",),
        (
            Coluna("cpf", "cpf", obrigatoria=True),
            Coluna("nome", obrigatoria=True),
            Coluna("data_nascimento", "data"),
            Coluna("email", "lista"),
            Coluna("telefone", "lista"),
            Coluna("login"),
            Coluna("senha"),
        ),
    ),
    "professor": Tabela(
        "professor",
        ("mat_professor",),
        (
            Coluna("mat_professor", obrigatoria=True),
            Coluna("cpf", "cpf"),
            Coluna("departamento"),
            Coluna("formacao", opcoes=FORMACOES),
            Coluna("data_admissao", "data"),
            Coluna("tipo_jornada_trabalho", opcoes=JORNADAS),
            Coluna("salario", "real"),
        ),
    ),
    "turma": Tabela(
        "turma",
        ("id_turma",),
        (
            Coluna("id_turma", "inteiro", gerada=True),
            Coluna("cod_disc", obrigatoria=True),
            Coluna("numero", "inteiro"),
            Coluna("ano", "inteiro"),
            Coluna("semestre", "inteiro"),
        ),
    ),
    "leciona": Tabela(
        "leciona",
        ("id_turma", "mat_professor"),
        (
            Coluna("id_turma", "inteiro", obrigatoria=True),
            Coluna("mat_professor", obrigatoria=True),
        ),
    ),
}


def converter(coluna, texto):
    texto = texto.strip()
    if texto == "" or texto.upper() == "NULL":
        return None
    if coluna.tipo in ("inteiro", "cpf"):
        return int(texto)
    if coluna.tipo == "real":
        return float(texto.replace(",", "."))
    if coluna.tipo == "data":
        if "/" in texto:
            return datetime.strptime(texto, "%d/%m/%Y").date()
        return date.fromisoformat(texto)
    if coluna.tipo == "lista":
        return [parte.strip() for parte in texto.split(",") if parte.strip()]
    if coluna.opcoes and texto not in coluna.opcoes:
        raise ValueError(f"Valor inválido para {coluna.nome}. Opções: {', '.join(coluna.opcoes)}")
    return texto
