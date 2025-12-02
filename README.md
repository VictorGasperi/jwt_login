# jwt_login

Aplicação de exemplo em FastAPI que demonstra autenticação com JWT (JSON Web Tokens) usando o fluxo OAuth2 Password.

## Visão geral

Este projeto implementa um backend mínimo com FastAPI que: 

- Autentica o usuário via `/token` (OAuth2 password) e retorna um access token (JWT).
- Possui rotas protegidas que exigem um Bearer token JWT para acesso (`/users/me` e `/users/me/items`).
- Demonstra como gerar, assinar e validar JWTs usando `python-jose`.

O arquivo principal é `app/main.py`.

## Dependências

As dependências estão listadas em `requirements.txt`:

- fastapi
- uvicorn
- python-jose
- python-multipart
- passlib
- bcrypt

Recomendado: Python 3.9+ (ou venv com versão compatível).

## Instalação

1. Crie e ative um ambiente virtual (recomendado):

```bash
python -m venv .venv
source .venv/bin/activate  # macOS / Linux; no Windows: .\.venv\Scripts\activate
```

2. Instale as dependências:

```bash
pip install -r requirements.txt
```

## Executando a aplicação

Para rodar no modo de desenvolvimento com reload:

```bash
uvicorn app.main:app --reload --port 8000
```

A aplicação estará disponível em `http://127.0.0.1:8000`.

A documentação automática do FastAPI pode ser acessada em:

- Swagger UI: `http://127.0.0.1:8000/docs`
- Redoc: `http://127.0.0.1:8000/redoc`

## Endpoints

- POST `/token` — Autenticação (OAuth2 password). Deve receber os campos `username` e `password` como `application/x-www-form-urlencoded` (form-data).
  - Retorna: `{ "access_token": "<token>", "token_type": "bearer" }`.

- GET `/users/me` — Retorna informações do usuário (modelo público `User`) a partir do token Bearer.

- GET `/users/me/items` — Retorna itens associados ao usuário (exemplo), requer token.

## Fluxo de autenticação (exemplo com curl)

1) Solicitar token (substitua `PASSWORD_AQUI` pela senha que estiver configurada no `fake_db` ou gere uma hash para teste):

```bash
curl -X POST "http://127.0.0.1:8000/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=victor&password=PASSWORD_AQUI"
```

Resposta esperada (exemplo):

```json
{
  "access_token": "eyJhbGciOiJIUzI1...",
  "token_type": "bearer"
}
```

2) Usar o token retornado para acessar as rotas protegidas:

```bash
curl -X GET "http://127.0.0.1:8000/users/me" \
  -H "Authorization: Bearer <SEU_TOKEN_AQUI>"
```

## Exemplos em Python (requests)

```python
import requests

# 1) Obter token
resp = requests.post(
    "http://127.0.0.1:8000/token",
    data={"username": "victor", "password": "PASSWORD_AQUI"}
)
print(resp.json())

token = resp.json().get("access_token")

# 2) Acessar rota protegida
resp2 = requests.get(
    "http://127.0.0.1:8000/users/me",
    headers={"Authorization": f"Bearer {token}"}
)
print(resp2.json())
```

## Como gerar um hash de senha localmente

Para gerar a `hashed_password` e testar facilmente, você pode usar a função `get_password_hash` exportada em `app/main.py`. Exemplo:

```bash
python -c "from app.main import get_password_hash; print(get_password_hash('sua_senha_aqui'))"
```

Copie o hash genrado e substitua o valor de `hashed_password` em `fake_db` (temporário, só para testes locais). Depois reinicie a aplicação.

## Gerar uma nova `SECRET_KEY`

Se quiser gerar uma nova chave secreta para testes:

```bash
openssl rand -hex 32
```

Configure essa chave em produção através de variável de ambiente.

## Estrutura do código

- `app/main.py` — Implementação principal da API e lógica de autenticação.
- `requirements.txt` — Dependências do projeto.

## Próximos passos / melhorias possíveis

- Substituir `fake_db` por um banco real (SQLite, PostgreSQL, etc.).
- Implementar endpoints de cadastro de usuários e refresh tokens.
- Armazenar `SECRET_KEY` em variáveis de ambiente.
  