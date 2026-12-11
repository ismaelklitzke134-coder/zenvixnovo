# Ambiente e reproducao

## Verificado

- Sistema operacional: Microsoft Windows 11 Pro, versao 10.0.26200, 64 bits.
- Python: 3.13.15.
- pip: 26.3.
- Git: 2.55.0.windows.3.
- PostgreSQL local: instalado em `C:\Program Files\PostgreSQL\18`.
- Versao do PostgreSQL e do psql: 18.6.
- Servico `postgresql-x64-18`: em execucao.
- Pasta do projeto estava vazia antes da criacao.
- Nenhum ambiente virtual local existia antes da inicializacao.
- A pasta atual nao era um repositorio Git.

## Pendente

- Validar a carga real de `.env` apos copiar o exemplo.
- Validar a configuracao de acesso ao PostgreSQL local.
- Criar banco e usuario somente em etapa futura autorizada.

## PostgreSQL

O executavel e o cliente foram verificados diretamente no diretorio da instalacao local.
O PostgreSQL nao foi configurado para o projeto nesta etapa: nao foram criados banco,
usuario ou tabela, e nenhum SQL foi executado.

O projeto usa `DATABASE_URL` para desenvolvimento e producao. O ambiente de testes usa
`TEST_DATABASE_URL`. Nenhum teste basico abre uma conexao de banco de dados.

Procedimento futuro, apos autorizacao:

1. Confirmar usuario e senha em arquivo `.env`.
2. Criar o banco e o usuario especificos da aplicacao.
3. Conceder apenas os privilegios necessarios.
4. Executar migracoes somente apos serem criadas para modelos aprovados.

## Variaveis

- `FLASK_ENV`: `development`, `testing` ou `production`.
- `SECRET_KEY`: chave secreta da aplicacao.
- `DATABASE_URL`: URL PostgreSQL de desenvolvimento ou producao.
- `TEST_DATABASE_URL`: URL PostgreSQL explicitamente usada em testes que exigirem banco.

Consulte `.env.example`, que contem apenas valores ficticios.

## Reproducao

1. Instalar Python 3.13, Git e PostgreSQL local.
2. Criar o ambiente virtual:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

3. Copiar `.env.example` para `.env` e ajustar as variaveis locais.
4. Executar `pytest`.
5. Executar `ruff check .`.
6. Iniciar com `python run.py`.

## Identidade visual

Os originais fornecidos permanecem na pasta-raiz do workspace:

- `Logo Zenvix Connect com Ponte Moderna.png`: logo horizontal.
- `Ícone de Ponte Azul Glossy.png`: icone isolado.

As copias organizadas ficam em `zenvix-connect/app/static/images/brand/`.
O template compartilhado `app/templates/base.html` utiliza `logo.png`, `icon.png`
e `favicon.png` sem alterar sua proporcao.
