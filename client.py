"""Cliente HTTP em Python para consumir a API GraphQL de gerenciamento acadêmico."""

import json
import sys
from typing import Any

import requests

URL_GRAPHQL = "http://127.0.0.1:8000/graphql"
TIMEOUT_SEGUNDOS = 10


def exibir_json(dados: Any) -> None:
    """Imprime um objeto em formato JSON legível preservando acentos."""
    print(json.dumps(dados, indent=2, ensure_ascii=False))


def executar_operacao(
    titulo: str,
    query: str,
    variables: dict[str, Any] | None = None,
    esperar_erro: bool = False,
) -> dict[str, Any]:
    """Envia uma requisição HTTP POST ao endpoint GraphQL e trata possíveis falhas."""
    print(f"\n{'=' * 70}")
    print(titulo)
    print(f"{'=' * 70}")

    payload: dict[str, Any] = {"query": query}
    if variables is not None:
        payload["variables"] = variables

    try:
        resposta = requests.post(
            URL_GRAPHQL,
            json=payload,
            timeout=TIMEOUT_SEGUNDOS,
        )
    except requests.exceptions.ConnectionError:
        print(
            f"[ERRO DE CONEXÃO] Não foi possível conectar ao servidor em {URL_GRAPHQL}. "
            "Verifique se o servidor Uvicorn está em execução."
        )
        sys.exit(1)
    except requests.exceptions.Timeout:
        print(
            f"[ERRO DE TIMEOUT] O servidor demorou mais de {TIMEOUT_SEGUNDOS}s para responder."
        )
        sys.exit(1)
    except requests.exceptions.RequestException as exc:
        print(f"[ERRO HTTP] Falha inesperada na requisição: {exc}")
        sys.exit(1)

    if resposta.status_code != 200:
        print(
            f"[ERRO HTTP INESPERADO] Status {resposta.status_code}: {resposta.text}"
        )
        sys.exit(1)

    try:
        corpo = resposta.json()
    except ValueError:
        print(
            f"[ERRO DE RESPOSTA] O servidor não retornou um JSON válido: {resposta.text}"
        )
        sys.exit(1)

    exibir_json(corpo)

    erros = corpo.get("errors")
    if erros:
        mensagens = "; ".join(erro.get("message", "Erro desconhecido") for erro in erros)
        if esperar_erro:
            print(f"[VALIDAÇÃO OK - ERRO ESPERADO] {mensagens}")
        else:
            print(f"[ERRO GRAPHQL INESPERADO] {mensagens}")
    elif esperar_erro:
        print("[ALERTA] Era esperado um erro GraphQL nesta operação, mas ela obteve sucesso.")

    return corpo


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    # 1. Consultar todos os cursos cadastrados
    executar_operacao(
        "1. Consultar todos os cursos cadastrados",
        """
        query {
          listarCursos {
            id
            nome
            cargaHoraria
          }
        }
        """,
    )

    # 2. Consultar todos os alunos, incluindo o nome de seus respectivos cursos
    executar_operacao(
        "2. Consultar todos os alunos com seus respectivos cursos",
        """
        query {
          listarAlunos {
            id
            nome
            email
            cursoId
            curso {
              nome
            }
          }
        }
        """,
    )

    # 3. Consultar um aluno específico pelo identificador
    executar_operacao(
        "3. Consultar um aluno específico pelo identificador (ID 1)",
        """
        query BuscarAluno($id: Int!) {
          buscarAluno(id: $id) {
            id
            nome
            email
            curso {
              id
              nome
              cargaHoraria
            }
          }
        }
        """,
        variables={"id": 1},
    )

    # 4. Consultar todos os alunos de determinado curso
    executar_operacao(
        "4. Consultar todos os alunos do curso 101",
        """
        query AlunosPorCurso($cursoId: Int!) {
          alunosPorCurso(cursoId: $cursoId) {
            id
            nome
            email
          }
        }
        """,
        variables={"cursoId": 101},
    )

    # 5. Cadastrar um novo aluno em um curso existente
    resposta_cadastro = executar_operacao(
        "5. Cadastrar um novo aluno em um curso existente",
        """
        mutation CadastrarAluno($nome: String!, $email: String!, $cursoId: Int!) {
          cadastrarAluno(nome: $nome, email: $email, cursoId: $cursoId) {
            id
            nome
            email
            cursoId
            curso {
              nome
            }
          }
        }
        """,
        variables={
            "nome": "Daniel",
            "email": "daniel@exemplo.com",
            "cursoId": 101,
        },
    )

    dados_cadastro = (resposta_cadastro.get("data") or {}).get("cadastrarAluno")
    if not dados_cadastro or "id" not in dados_cadastro:
        print(
            "[ERRO FATAL] Não foi possível obter o ID do aluno cadastrado para prosseguir."
        )
        sys.exit(1)

    novo_aluno_id: int = dados_cadastro["id"]

    # 6. Consultar o aluno cadastrado, incluindo nome e carga horária do curso
    executar_operacao(
        f"6. Consultar o aluno cadastrado (ID {novo_aluno_id}) com nome e carga horária do curso",
        """
        query BuscarAlunoCadastrado($id: Int!) {
          buscarAluno(id: $id) {
            id
            nome
            email
            curso {
              nome
              cargaHoraria
            }
          }
        }
        """,
        variables={"id": novo_aluno_id},
    )

    # 7. Atualizar o e-mail desse aluno
    executar_operacao(
        f"7. Atualizar o e-mail do aluno cadastrado (ID {novo_aluno_id})",
        """
        mutation AtualizarEmail($id: Int!, $email: String!) {
          atualizarEmail(id: $id, email: $email) {
            id
            nome
            email
          }
        }
        """,
        variables={
            "id": novo_aluno_id,
            "email": "daniel.silva@exemplo.com",
        },
    )

    # 8. Consultar novamente o aluno para verificar a atualização
    executar_operacao(
        f"8. Consultar novamente o aluno (ID {novo_aluno_id}) para confirmar atualização",
        """
        query VerificarAtualizacao($id: Int!) {
          buscarAluno(id: $id) {
            id
            nome
            email
            curso {
              nome
              cargaHoraria
            }
          }
        }
        """,
        variables={"id": novo_aluno_id},
    )

    # 9. Excluir o aluno cadastrado
    executar_operacao(
        f"9. Excluir o aluno cadastrado (ID {novo_aluno_id})",
        """
        mutation ExcluirAluno($id: Int!) {
          excluirAluno(id: $id)
        }
        """,
        variables={"id": novo_aluno_id},
    )

    # 10. Tentar cadastrar um aluno com cursoId: 999, verificando o tratamento do erro
    executar_operacao(
        "10. Tentar cadastrar um aluno com curso inexistente (cursoId: 999)",
        """
        mutation CadastrarAlunoCursoInvalido($nome: String!, $email: String!, $cursoId: Int!) {
          cadastrarAluno(nome: $nome, email: $email, cursoId: $cursoId) {
            id
            nome
          }
        }
        """,
        variables={
            "nome": "Aluno Teste",
            "email": "teste@exemplo.com",
            "cursoId": 999,
        },
        esperar_erro=True,
    )

    print(f"\n{'=' * 70}")
    print("Execução das 10 operações concluída com sucesso.")
    print(f"{'=' * 70}")


if __name__ == "__main__":
    main()
