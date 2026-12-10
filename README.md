# Monitor de Vagas

Monitor automático de vagas de estágio e júnior: coleta vagas de fontes públicas em
horários agendados, guarda sem duplicatas, cruza com o perfil de cada usuário e avisa
pelo Telegram (na hora) e por e-mail (um resumo por dia). Um painel mostra quantas
vagas chegam por dia, por área, por tipo e por fonte.

> **Status:** MVP pronto (Sprints 1 e 2) e pronto para deploy: front na Vercel e API,
> worker e banco no Render. O passo a passo está em [`docs/deploy.md`](docs/deploy.md).

## O que ele faz

- **Coleta** a cada 6 h de duas fontes: a API pública do Greenhouse (36 empresas) e
  as issues dos repositórios `frontendbr/vagas` e `backend-br/vagas` no GitHub.
- **Normaliza e deduplica:** cidade vira "Cidade - UF", remoto é detectado no texto e a
  mesma vaga vinda de duas fontes entra uma vez só.
- **Perfil** com palavras-chave, cidade, nível (estágio ou júnior) e se aceita remoto.
- **Alertas no Telegram** para cada vaga nova que combina com o perfil, sem nunca
  repetir. A conta é conectada com um código de 6 dígitos (`/start 123456`).
- **Resumo diário por e-mail** com as vagas das últimas 24 h.
- **Painel** público em `/painel` com as tendências (Recharts).

Números reais da coleta e dos testes em [`docs/metricas.md`](docs/metricas.md): no
dia 01/12/2026 eram 60 vagas, 26 de estágio e 34 de júnior.

## Como funciona

```mermaid
flowchart LR
    F["Greenhouse + GitHub"] --> W["worker<br/>coleta, dedup, matching"]
    W --> DB[("PostgreSQL")]
    W --> T["Telegram"]
    W --> E["E-mail diário"]
    DB <--> A["API FastAPI"]
    A <--> S["Site Next.js"]
```

O diagrama completo, o passo a passo de uma coleta, o vínculo do Telegram e o modelo
do banco estão em [`docs/arquitetura.md`](docs/arquitetura.md).

| Camada | Tecnologia |
|---|---|
| Front | Next.js 16 (Server Components e Server Actions), TypeScript, Tailwind, Recharts |
| API | FastAPI, login com JWT em cookie httpOnly e senha com argon2id |
| Coleta e agendamento | httpx, APScheduler num processo `worker` separado |
| Notificações | Bot do Telegram (`getUpdates`) e SMTP (Mailpit no ambiente local) |
| Banco | PostgreSQL, SQLAlchemy, Alembic |
| Testes | pytest (com Postgres de verdade), Vitest, Playwright (E2E) |
| Infra | Docker Compose, GitHub Actions (um workflow com um job por pasta) |
| Deploy | Vercel (front), Render (API, worker e Postgres, via `render.yaml`) |

### Decisões de arquitetura (ADRs)

| ADR | Assunto |
|---|---|
| [0001](docs/adr/0001-monorepo.md) | Monorepo com backend e frontend |
| [0002](docs/adr/0002-coletores-plugaveis.md) | Coletores plugáveis e cliente HTTP responsável |
| [0003](docs/adr/0003-scraping-responsavel.md) | Fontes escolhidas e scraping responsável |
| [0004](docs/adr/0004-worker-e-pipeline.md) | Worker, scheduler e pipeline de coleta |
| [0005](docs/adr/0005-front-busca-no-servidor.md) | Front busca no servidor (sem CORS) |
| [0006](docs/adr/0006-autenticacao.md) | Autenticação |
| [0007](docs/adr/0007-perfil-e-matching.md) | Perfil e matching por regras |
| [0008](docs/adr/0008-vinculo-do-telegram.md) | Vínculo do Telegram por código |
| [0009](docs/adr/0009-resumo-diario-por-email.md) | Resumo diário por e-mail |
| [0010](docs/adr/0010-deploy.md) | Deploy na Vercel e no Render |

## Como rodar localmente

Os comandos abaixo são para **PowerShell** (Windows). Rode um por vez.

### 1. Pré-requisitos

- [Git](https://git-scm.com/download/win)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) aberto e rodando
- Opcional: `make`, para usar os atalhos. Instale com:

```powershell
winget install --id ezwinports.make -e
```

Depois de instalar, feche e abra o terminal para o `make` entrar no PATH.

### 2. Baixar o projeto e criar o `.env`

```powershell
git clone https://github.com/joaopedrofmontrezor/monitor-de-vagas.git
```

```powershell
cd monitor-de-vagas
```

```powershell
Copy-Item .env.example .env
```

Os valores padrão do `.env` já funcionam. Só mude `POSTGRES_PORTA` se você já tiver
um Postgres instalado usando a porta 5432.

### 3. Subir tudo

```powershell
docker compose up -d --build
```

A primeira vez demora alguns minutos (baixa as imagens e instala as dependências).
Depois confira:

- <http://localhost:3000/vagas> é o site (lista de vagas com busca e filtros);
  <http://localhost:3000/painel> mostra o painel, <http://localhost:3000/cadastro> cria
  a conta e <http://localhost:3000/perfil> guarda o que você procura
- <http://localhost:8025> é a caixa de entrada do Mailpit, onde chegam os e-mails
- <http://localhost:8000/health> deve mostrar `{"status":"ok","banco":"ok"}`
- <http://localhost:8000/docs> mostra a documentação interativa da API

```powershell
docker compose ps
```

Na primeira vez (e sempre que alguém adicionar uma migration), crie/atualize as
tabelas do banco:

```powershell
docker compose run --rm api alembic upgrade head
```

Os serviços `db`, `api`, `worker`, `mailpit` e `frontend` devem aparecer como `running` (o `db` e
a `api` como `healthy`).

### 4. Comandos do dia a dia

Com `make` instalado, use a coluna da esquerda. Sem `make`, a da direita faz o mesmo.

| Atalho | Comando equivalente |
|---|---|
| `make up` | `docker compose up -d --build` |
| `make down` | `docker compose down` |
| `make logs` | `docker compose logs -f api worker frontend` |
| `make test` | `docker compose run --rm api pytest` |
| `make lint` | `docker compose run --rm api ruff check .` |
| `make format` | `docker compose run --rm api ruff format .` |
| `make psql` | `docker compose exec db psql -U monitor -d monitor_vagas` |
| `make migrate` | `docker compose run --rm api alembic upgrade head` |
| `make migration m="..."` | `docker compose run --rm api alembic revision --autogenerate -m "..."` |
| `make coletar` | `docker compose run --rm worker python -m app.worker.coletar` |
| `make coletar c=greenhouse` | `docker compose run --rm worker python -m app.worker.coletar greenhouse` |
| `make resumo` | `docker compose run --rm worker python -m app.worker.resumo` |

O `make coletar` roda a coleta uma vez, na hora, e mostra quantas vagas vieram, quantas
eram novas e quantas já estavam no banco. O worker faz a mesma coisa sozinho, no
intervalo de cada coletor (veja `docker compose logs -f worker`). Quando o worker
reinicia, ele olha a última coleta no banco e não coleta de novo antes do intervalo.

### 5. Telegram e e-mail

**Telegram.** Cada pessoa do time usa o próprio bot de teste (dois workers lendo o
mesmo bot dão erro `409 Conflict`):

1. No Telegram, fale com o [@BotFather](https://t.me/BotFather), mande `/newbot` e
   siga as instruções. Ele devolve o token e o usuário do bot.
2. No `.env`, preencha `TELEGRAM_BOT_TOKEN` e `TELEGRAM_BOT_USUARIO` (sem o `@`).
3. Recrie a API e o worker:

```powershell
docker compose up -d api worker
```

4. Em <http://localhost:3000/perfil>, clique em "Gerar código" e abra o link do bot
   (ou mande `/start` seguido do código). Em até 5 s o worker conecta a conta e o bot
   responde. Clique em "Já mandei, atualizar".

Para mandar uma mensagem de teste direto pelo bot, sem passar pelo site:
`docker compose run --rm worker python -m app.notificacoes.telegram --chat-id SEU_CHAT_ID`.

**E-mail.** No Docker o worker manda tudo para o Mailpit: nenhum e-mail sai de
verdade. O resumo sai todo dia às 8 h (`RESUMO_HORA`); para mandar agora, rode
`make resumo` (ou o comando da tabela acima) e abra <http://localhost:8025>. Só recebe
quem teve alerta nas últimas 24 h.

### 6. Rodar os testes fora do Docker (opcional)

Útil para o VS Code achar os imports e rodar os testes pelo editor. Precisa do
[Python 3.12+](https://www.python.org/downloads/).

```powershell
cd backend
```

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\Activate.ps1
```

```powershell
pip install -e ".[dev]"
```

```powershell
pytest
```

Os testes de integração precisam do banco: com o `docker compose up` rodando, eles
usam o Postgres do container pela porta 5432 e aplicam as migrations sozinhos antes
de rodar. Sem o banco, eles são pulados (aparecem
como `SKIPPED`), e os testes unitários rodam normalmente.

Os testes **não usam o banco do app**: eles criam e usam um banco separado com o mesmo
nome e o sufixo `_teste` (ex.: `monitor_vagas_teste`), no mesmo Postgres. Assim as
vagas coletadas de verdade não atrapalham os testes, e os testes não mexem nelas. Vale
também para o `make test` / `docker compose run --rm api pytest`.

Se o PowerShell bloquear o `Activate.ps1`, libere scripts só para o seu usuário:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### 7. Desenvolver o front: sempre fora do Docker

O serviço `frontend` do compose serve só para ver tudo junto. **Dentro do Docker o
front não recarrega sozinho** quando você salva um arquivo (o Next 16 usa Turbopack,
que não percebe as mudanças dos arquivos montados do Windows) e cada página leva de
10 a 60 s para compilar. Para mexer no front, rode o `npm run dev` direto no Windows,
como a documentação do Next recomenda. Precisa do [Node.js 24.15+](https://nodejs.org/)
e da API no ar (`docker compose up -d db api`).

```powershell
cd frontend
```

```powershell
npm ci
```

```powershell
npm run dev -- --port 3001
```

Abra <http://localhost:3001/vagas>. Sem a variável `API_URL`, o front usa
`http://localhost:8000`. Antes do commit, rode `npm run lint` e `npm test` (o CI roda
os dois, mais `tsc --noEmit` e `npm run build`).

O teste de fumaça com Playwright (cadastro → perfil → vagas, com navegador de verdade)
tem o próprio guia em [`frontend/e2e/README.md`](frontend/e2e/README.md). No CI ele
roda em todo PR que mexe no front, no back ou na infra.

### Problemas comuns

- **`port is already allocated`**: outra coisa usa a porta. Troque `POSTGRES_PORTA`,
  `API_PORTA`, `FRONT_PORTA` ou `MAILPIT_PORTA` no `.env` e rode `docker compose up -d`
  de novo. Quem criou o `.env` antes da Sprint 2 terminar pode copiar as linhas novas
  do `.env.example` (Telegram, e-mail e portas).
- **Erro 500 ou "column ... does not exist" depois de puxar a `main`**: faltam
  migrations. Rode `docker compose up -d --build` e
  `docker compose run --rm api alembic upgrade head`.
- **`Module not found: Can't resolve 'recharts'` (ou outra biblioteca) no front do
  Docker** depois de puxar a `main`: o `node_modules` do container fica num volume
  que o `--build` reaproveita. Recrie o front com volumes novos:
  `docker compose up -d --build --renew-anon-volumes frontend`. Quem roda o front com
  `npm run dev` só precisa de `npm ci` dentro de `frontend`.
- **`dependency failed to start: container ... api ... is unhealthy`**: a API demorou
  para subir. Veja `docker compose logs api --tail 40`; se terminar em
  `Application startup complete.`, rode `docker compose up -d` de novo.
- **O bot não responde ao `/start`**: confira `docker compose logs worker`. Sem
  `TELEGRAM_BOT_TOKEN` o vínculo fica desligado; `409 Conflict` quer dizer que outro
  worker está lendo o mesmo bot.
- **A API não recarrega quando salvo um arquivo**: o compose já liga o modo polling
  para o Windows. Se continuar, rode `docker compose restart api`.
- **`/health` responde 503**: o banco não está de pé. Veja `docker compose logs db`.

## Estrutura do repositório

```
backend/       API, worker, coletores, notificações e testes (Python)
frontend/      site em Next.js (src/app, src/components, src/lib) e e2e/ (Playwright)
docs/adr/      decisões de arquitetura
docs/          arquitetura.md (diagramas), metricas.md (números medidos) e deploy.md
render.yaml    Blueprint do Render (API, worker e banco)
scripts/       importador do backlog e checagem do CI (sem comentários nos .py)
```

## Scraping responsável

O projeto só coleta de fontes cujos termos de uso permitem, prefere API a HTML,
respeita o `robots.txt`, se identifica no User-Agent e limita a frequência das
requisições:

- **Gupy e Vagas.com ficaram de fora** pelos termos de uso; a Nube foi adiada.
- **Só APIs públicas:** a Job Board API do Greenhouse e a API REST do GitHub.
- **No máximo uma coleta a cada 6 h** por fonte, 2 s entre requisições ao mesmo
  domínio, User-Agent com o nome do projeto e cache em disco de 1 h.
- **O detalhe da vaga só é pedido** para as que passaram no filtro de nível e de local.
- **Os testes nunca acessam os sites:** usam respostas salvas em `tests/fixtures/`, e um
  teste de contrato garante que todo coletor novo tenha as dele.

A análise completa das fontes está no [ADR-0003](docs/adr/0003-scraping-responsavel.md).

## Contribuindo

Fluxo de branch, padrão de commits e Definition of Done estão no
[CONTRIBUTING.md](CONTRIBUTING.md).

## Time

| | GitHub | Área |
|---|---|---|
| João Pedro | [@joaopedrofmontrezor](https://github.com/joaopedrofmontrezor) | Dados e coleta |
| Vinicius | [@ViniciusBovo](https://github.com/ViniciusBovo) | Infra e qualidade |
| Lucas | [@Lucascatto-z](https://github.com/Lucascatto-z) | Produto e notificações |
