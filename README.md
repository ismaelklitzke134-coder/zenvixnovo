# Zenvix Connect 2.0

Zenvix Connect 2.0 e uma plataforma para aproximar clientes, profissionais autonomos e
empresas de construcao, reformas, instalacoes, acabamentos e manutencao.

## Tecnologias

- Python
- Flask
- PostgreSQL
- SQLAlchemy e Flask-SQLAlchemy
- Flask-Migrate
- Flask-Login
- Pytest
- Ruff
- Jinja2

## Estrutura

- `app/`: application factory, extensoes e modulos preparados.
- `app/core/`: rotas basicas da aplicacao.
- `app/search/`: busca validada e estado sem resultados enquanto o catalogo nao existe.
- `app/templates/`: template base e paginas HTML compartilhadas.
- `app/static/css/`: folhas de estilo.
- `app/static/images/brand/`: logo, icone e favicon.
- `migrations/`: diretorio preparado para Flask-Migrate.
- `tests/`: testes basicos e configuracao de Pytest.
- `docs/`: documentacao de arquitetura e reproducao.
- `config.py`: configuracoes de ambiente.
- `run.py`: ponto de inicializacao da aplicacao.

## Ambiente virtual

No Windows, no diretorio do projeto:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Testes

```powershell
pytest
```

Os testes usam explicitamente o ambiente `testing` e um `TEST_DATABASE_URL` efêmero
configurado pela suíte. Esse backend é exclusivo dos testes; desenvolvimento e produção
exigem uma URL PostgreSQL explícita em `DATABASE_URL`.

O ambiente local pode ser configurado por um arquivo `.env`. Ele nao sobrescreve variaveis
ja definidas no processo. Variaveis no ambiente do sistema devem ter precedencia.

## Qualidade

```powershell
ruff check .
```

## Executar

```powershell
copy .env.example .env
$env:FLASK_ENV = "development"
python run.py
```

A pagina inicial oferece pesquisa por servico/localidade e filtros para profissionais
ou empresas. A rota `/buscar` valida a entrada e informa que o catalogo ainda nao foi
integrado. Nenhum prestador ou resultado ficticio e apresentado.

Links para entrar e cadastro estao identificados como indisponiveis nesta etapa.
Contato, suporte, termos e politica de privacidade permanecem pendentes; nao foram
inventados enderecos ou documentos legais.

Em producao, `SECRET_KEY` deve ter pelo menos 32 caracteres e `DATABASE_URL` deve
usar uma URL PostgreSQL valida. O aplicativo rejeita a inicializacao se algum requisito
faltar.

Os cookies de sessao sao HttpOnly e usam SameSite=Lax. Em producao, tambem usam Secure.
O tempo de vida configurado da sessao e de oito horas.

O arquivo [base.html](app/templates/base.html) reutiliza cabecalho e rodape. A logo
esta em `app/static/images/brand/logo.png`; o icone esta em
`app/static/images/brand/icon.png`; o favicon usa `favicon.png`.

Altere os valores ficticios antes de usar um banco real. A aplicacao nao cria tabelas nesta etapa.
