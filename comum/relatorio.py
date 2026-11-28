from datetime import datetime
from pathlib import Path

from .exibicao import tabela_markdown, tabela_texto


class Relatorio:
    def __init__(self, titulo, arquivo=None):
        self.arquivo = Path(arquivo) if arquivo else None
        self.partes = [f"# {titulo}", f"Gerado em {datetime.now():%d/%m/%Y %H:%M:%S}."]
        print(f"\n{titulo}\n{'=' * len(titulo)}")

    def secao(self, titulo):
        self.partes.append(f"## {titulo}")
        print(f"\n== {titulo} ==")

    def passo(self, titulo):
        self.partes.append(f"### {titulo}")
        print(f"\n-- {titulo}")

    def texto(self, texto):
        self.partes.append(texto)
        print(texto)

    def codigo(self, conteudo, linguagem=""):
        self.partes.append(f"```{linguagem}\n{conteudo}\n```")
        print(conteudo)

    def tabela(self, linhas, colunas=None):
        self.partes.append(tabela_markdown(linhas, colunas))
        print(tabela_texto(linhas, colunas))

    def salvar(self):
        if self.arquivo:
            self.arquivo.parent.mkdir(parents=True, exist_ok=True)
            self.arquivo.write_text("\n\n".join(self.partes) + "\n", encoding="utf-8")
            print(f"\nRelatório salvo em {self.arquivo}")
