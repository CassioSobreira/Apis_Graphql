# API Acadêmica GraphQL — Lista 12 (Sistemas Distribuídos)

Aplicação de gerenciamento acadêmico (Alunos e Cursos) desenvolvida para a atividade **Lista 12 – APIs Modernas – GraphQL** da disciplina de Sistemas Distribuídos e Programação Paralela.

## Objetivo

Demonstrar a construção e o consumo de uma API GraphQL com comunicação entre processos independentes via HTTP:

- Um **servidor GraphQL** ([`app.py`](app.py)) que gerencia alunos e cursos relacionados em memória (relacionamento `1:N`).
- Um **cliente Python independente** ([`client.py`](client.py)) que consome exclusivamente o endpoint HTTP da API usando `requests`, sem acesso direto ao código ou às estruturas de dados do servidor.

## Tecnologias utilizadas

- **Python 3**
- **FastAPI** — framework web ASGI que hospeda a API.
- **Strawberry GraphQL** — definição do esquema GraphQL, tipos, queries, mutations, resolvers e interface GraphiQL.
- **Uvicorn** — servidor ASGI para executar a aplicação.
- **Requests** — cliente HTTP utilizado pelo `client.py`.

## Arquitetura

```text
+-----------------------+       HTTP POST /graphql (JSON)       +----------------------------------+
|   client.py           | ------------------------------------> |   app.py (FastAPI + Strawberry)  |
|   (processo cliente)  | <------------------------------------ |   CURSOS (dict)  1:N  ALUNOS     |
|   Biblioteca requests |        Resposta GraphQL (JSON)        |   Resolver dinâmico: Aluno.curso |
+-----------------------+                                       +----------------------------------+
```

- **Armazenamento em memória:** os dados ficam em dois dicionários independentes (`CURSOS` e `ALUNOS`), relacionados pelo campo `curso_id`. O campo `curso` de `Aluno` é resolvido dinamicamente pelo resolver GraphQL sem duplicação de dados.
- **Persistência:** os dados são armazenados **exclusivamente em memória** e são reinicializados para o estado inicial sempre que o servidor for reiniciado.

## Estrutura do projeto

```text
.
├── app.py              # Servidor FastAPI + Strawberry GraphQL
├── client.py           # Cliente HTTP independente (10 operações automáticas)
├── requirements.txt    # Dependências do projeto
├── README.md           # Documentação e instruções de execução
└── .gitignore          # Exclusão de ambiente virtual, caches e temporários
```

## Configuração do ambiente virtual e instalação

### 1. Criar e ativar o ambiente virtual

**Windows (PowerShell):**

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

**Windows (Prompt de Comando — CMD):**

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Instalar as dependências

Com o ambiente virtual ativado:

```bash
python -m pip install -r requirements.txt
```

## Como executar

A aplicação deve ser executada em **dois terminais (processos) independentes**.

### 1. Iniciar o servidor GraphQL (Terminal 1)

```bash
python -m uvicorn app:app --reload
```

- Endpoint GraphQL e interface **GraphiQL**: `http://127.0.0.1:8000/graphql`

### 2. Executar o cliente Python (Terminal 2)

Com o servidor em execução e o ambiente virtual ativado:

```bash
python client.py
```

O cliente executará automaticamente, em ordem:
1. Consulta de todos os cursos.
2. Consulta de todos os alunos com o nome do curso.
3. Consulta de um aluno específico por ID.
4. Consulta de alunos por curso (`cursoId: 101`).
5. Cadastro de novo aluno em curso existente.
6. Consulta do aluno recém-cadastrado (usando o ID retornado) com nome e carga horária do curso.
7. Atualização do e-mail do aluno cadastrado.
8. Nova consulta para confirmar a atualização.
9. Exclusão do aluno cadastrado.
10. Tentativa de cadastro com `cursoId: 999` para validar o tratamento de erro GraphQL.

## Exemplos de operações no GraphiQL

Acesse `http://127.0.0.1:8000/graphql` no navegador para testar as operações interativamente.

### Teste 1 — Consultar alunos com seus cursos

```graphql
query {
  listarAlunos {
    id
    nome
    curso {
      nome
      cargaHoraria
    }
  }
}
```

### Teste 2 — Consultar alunos de um curso

```graphql
query {
  alunosPorCurso(cursoId: 101) {
    id
    nome
    email
  }
}
```

### Teste 3 — Cadastrar um aluno

```graphql
mutation {
  cadastrarAluno(
    nome: "Daniel"
    email: "daniel@exemplo.com"
    cursoId: 101
  ) {
    id
    nome
    curso {
      nome
    }
  }
}
```

### Teste 4 — Verificar relacionamento inexistente

```graphql
mutation {
  cadastrarAluno(
    nome: "Aluno Teste"
    email: "teste@exemplo.com"
    cursoId: 999
  ) {
    id
    nome
  }
}
```

### Outras operações disponíveis

```graphql
# Consultar total de alunos e buscar curso específico
query {
  totalAlunos
  buscarCurso(id: 102) {
    id
    nome
    cargaHoraria
  }
}

# Atualizar e-mail de um aluno
mutation {
  atualizarEmail(id: 4, email: "daniel.novo@exemplo.com") {
    id
    nome
    email
  }
}

# Excluir aluno
mutation {
  excluirAluno(id: 4)
}
```

## Orientações para reproduzir os testes

1. Inicie o servidor (`python -m uvicorn app:app --reload`) para garantir o estado inicial em memória (3 cursos: `101`, `102`, `103` e 3 alunos: `1`, `2`, `3`).
2. Execute `python client.py` em outro terminal. Como a operação 9 exclui o aluno criado na operação 5, o cliente preserva os 3 alunos originais ao final da execução.
3. Caso realize cadastros manuais no GraphiQL antes de rodar `client.py` (por exemplo, o Teste 3 com `daniel@exemplo.com`), exclua o registro criado usando `excluirAluno(id: ...)` ou reinicie o servidor para evitar conflito de e-mail duplicado ao executar o cliente.
4. Para verificar o comportamento do cliente com servidor indisponível, interrompa o Uvicorn (`Ctrl+C`) e execute `python client.py`.
