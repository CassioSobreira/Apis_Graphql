"""Servidor GraphQL de gerenciamento acadêmico (Alunos e Cursos)."""

from typing import Optional

import strawberry
from fastapi import FastAPI
from graphql import GraphQLError
from strawberry.fastapi import GraphQLRouter

# Tabelas simuladas em memória (os dados são reinicializados ao reiniciar o servidor)
CURSOS: dict[int, dict[str, int | str]] = {
    101: {"id": 101, "nome": "Ciência da Computação", "carga_horaria": 3200},
    102: {"id": 102, "nome": "Engenharia de Software", "carga_horaria": 3600},
    103: {"id": 103, "nome": "Sistemas de Informação", "carga_horaria": 3000},
}

ALUNOS: dict[int, dict[str, int | str]] = {
    1: {"id": 1, "nome": "Ana", "email": "ana@exemplo.com", "curso_id": 101},
    2: {"id": 2, "nome": "Bruno", "email": "bruno@exemplo.com", "curso_id": 102},
    3: {"id": 3, "nome": "Carla", "email": "carla@exemplo.com", "curso_id": 103},
}

# Contador sequencial para evitar reutilização e colisão de IDs após exclusões
proximo_id_aluno: int = max(ALUNOS.keys(), default=0) + 1


@strawberry.type
class Curso:
    id: int
    nome: str
    carga_horaria: int


@strawberry.type
class Aluno:
    id: int
    nome: str
    email: str
    curso_id: int

    @strawberry.field
    def curso(self) -> Optional[Curso]:
        """Resolve dinamicamente o curso associado ao aluno a partir de curso_id."""
        dados_curso = CURSOS.get(self.curso_id)
        if dados_curso is None:
            return None
        return _criar_curso(dados_curso)


def _criar_curso(dados: dict[str, int | str]) -> Curso:
    return Curso(
        id=int(dados["id"]),
        nome=str(dados["nome"]),
        carga_horaria=int(dados["carga_horaria"]),
    )


def _criar_aluno(dados: dict[str, int | str]) -> Aluno:
    return Aluno(
        id=int(dados["id"]),
        nome=str(dados["nome"]),
        email=str(dados["email"]),
        curso_id=int(dados["curso_id"]),
    )


def _email_ja_cadastrado(email: str, ignorar_id: Optional[int] = None) -> bool:
    email_normalizado = email.lower()
    return any(
        aluno_id != ignorar_id and str(dados["email"]).lower() == email_normalizado
        for aluno_id, dados in ALUNOS.items()
    )


@strawberry.type
class Query:
    @strawberry.field
    def listar_alunos(self) -> list[Aluno]:
        return [_criar_aluno(dados) for dados in ALUNOS.values()]

    @strawberry.field
    def buscar_aluno(self, id: int) -> Optional[Aluno]:
        dados = ALUNOS.get(id)
        return _criar_aluno(dados) if dados is not None else None

    @strawberry.field
    def listar_cursos(self) -> list[Curso]:
        return [_criar_curso(dados) for dados in CURSOS.values()]

    @strawberry.field
    def buscar_curso(self, id: int) -> Optional[Curso]:
        dados = CURSOS.get(id)
        return _criar_curso(dados) if dados is not None else None

    @strawberry.field
    def alunos_por_curso(self, curso_id: int) -> list[Aluno]:
        return [
            _criar_aluno(dados)
            for dados in ALUNOS.values()
            if int(dados["curso_id"]) == curso_id
        ]

    @strawberry.field
    def total_alunos(self) -> int:
        return len(ALUNOS)


@strawberry.type
class Mutation:
    @strawberry.mutation
    def cadastrar_aluno(self, nome: str, email: str, curso_id: int) -> Aluno:
        global proximo_id_aluno

        nome_limpo = nome.strip()
        email_limpo = email.strip()

        if not nome_limpo:
            raise GraphQLError("O nome do aluno não pode ser vazio.")

        if not email_limpo:
            raise GraphQLError("O e-mail do aluno não pode ser vazio.")

        if _email_ja_cadastrado(email_limpo):
            raise GraphQLError(
                f"Já existe um aluno cadastrado com o e-mail '{email_limpo}'."
            )

        if curso_id not in CURSOS:
            raise GraphQLError(f"Curso com ID {curso_id} não encontrado.")

        novo_id = proximo_id_aluno
        proximo_id_aluno += 1

        novo_registro: dict[str, int | str] = {
            "id": novo_id,
            "nome": nome_limpo,
            "email": email_limpo,
            "curso_id": curso_id,
        }
        ALUNOS[novo_id] = novo_registro
        return _criar_aluno(novo_registro)

    @strawberry.mutation
    def atualizar_email(self, id: int, email: str) -> Aluno:
        dados = ALUNOS.get(id)
        if dados is None:
            raise GraphQLError(f"Aluno com ID {id} não encontrado.")

        email_limpo = email.strip()
        if not email_limpo:
            raise GraphQLError("O e-mail do aluno não pode ser vazio.")

        if _email_ja_cadastrado(email_limpo, ignorar_id=id):
            raise GraphQLError(
                f"Já existe outro aluno cadastrado com o e-mail '{email_limpo}'."
            )

        dados["email"] = email_limpo
        return _criar_aluno(dados)

    @strawberry.mutation
    def excluir_aluno(self, id: int) -> str:
        dados = ALUNOS.get(id)
        if dados is None:
            raise GraphQLError(f"Aluno com ID {id} não encontrado.")

        del ALUNOS[id]
        return f"Aluno '{dados['nome']}' (ID {id}) excluído com sucesso."


schema = strawberry.Schema(query=Query, mutation=Mutation)
graphql_app = GraphQLRouter(schema, graphql_ide="graphiql")

app = FastAPI(
    title="API Acadêmica GraphQL",
    description="API GraphQL para gerenciamento de alunos e cursos em memória.",
)
app.include_router(graphql_app, prefix="/graphql")
