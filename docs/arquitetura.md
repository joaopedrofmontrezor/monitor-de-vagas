# Arquitetura do Monitor de Vagas

Visão geral de como as peças conversam. O porquê de cada decisão está nos
[ADRs](adr/). Os diagramas são Mermaid: o GitHub desenha sozinho.

## Componentes

```mermaid
flowchart TB
    subgraph Fontes["Fontes públicas"]
        GH["Greenhouse<br/>Job Board API"]
        GIT["GitHub<br/>frontendbr / backend-br"]
    end

    subgraph Worker["worker (APScheduler)"]
        COL["coleta<br/>a cada 6 h por coletor"]
        PIPE["pipeline<br/>normaliza + dedup"]
        MAT["matching<br/>vagas novas x perfis"]
        VINC["vínculo do Telegram<br/>getUpdates a cada 5 s"]
        RES["resumo por e-mail<br/>todo dia às 8 h"]
    end

    DB[("PostgreSQL")]
    API["API<br/>FastAPI"]
    WEB["Site<br/>Next.js (Server Components)"]
    TG["Bot do Telegram"]
    SMTP["SMTP<br/>(Mailpit no local)"]
    U(("Usuário"))

    GH --> COL
    GIT --> COL
    COL --> PIPE --> DB
    PIPE -- "ids das vagas novas" --> MAT
    MAT -- "alertas_enviados" --> DB
    MAT -- "sendMessage" --> TG
    TG -- "/start 123456" --> VINC
    VINC -- "telegram_chat_id" --> DB
    RES -- "lê as últimas 24 h" --> DB
    RES --> SMTP
    API <--> DB
    WEB -- "servidor do Next chama a API" --> API
    U --> WEB
    TG --> U
    SMTP --> U
```

- **Dois processos Python**, com o mesmo código e o mesmo banco: a `api` (FastAPI)
  responde ao site, e o `worker` faz todo o trabalho agendado. Um não depende do outro
  estar de pé ([ADR-0004](adr/0004-worker-e-pipeline.md)).
- **O navegador nunca chama a API.** Quem chama é o servidor do Next (Server Components
  e Server Actions); o cookie de sessão é httpOnly e não há CORS
  ([ADR-0005](adr/0005-front-busca-no-servidor.md), [ADR-0006](adr/0006-autenticacao.md)).
- **Coletores são plugáveis:** cada fonte implementa `coletar() -> list[VagaColetada]`
  e entra no registro; o pipeline cuida do resto
  ([ADR-0002](adr/0002-coletores-plugaveis.md)).

## Uma coleta, do começo ao alerta

```mermaid
sequenceDiagram
    autonumber
    participant S as Scheduler (worker)
    participant C as Coletor
    participant P as Pipeline
    participant DB as Postgres
    participant M as Matching
    participant T as Telegram

    S->>DB: grava execucoes_coleta (início)
    S->>C: coletar()
    C-->>S: list[VagaColetada]
    S->>P: normaliza cidade, título e remoto
    P->>DB: INSERT ... ON CONFLICT DO NOTHING RETURNING id
    DB-->>P: ids das vagas novas
    P->>DB: fecha a execução (novas, duplicadas, erro)
    S->>M: ids novos x perfis ativos
    loop cada vaga que combina
        M->>DB: INSERT alertas_enviados (UNIQUE usuário+vaga) + commit
        M->>T: sendMessage (se o usuário conectou o Telegram)
        M->>DB: telegram_enviado_em
    end
```

Rodar a mesma coleta duas vezes não duplica vaga (UNIQUE em `url_canonica` e
`chave_conteudo`, [ADR-0003](adr/0003-scraping-responsavel.md)) nem alerta (UNIQUE em
`usuario_id, vaga_id`, [ADR-0007](adr/0007-perfil-e-matching.md)).

## Conectar o Telegram

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuário
    participant W as Site (/perfil)
    participant A as API
    participant DB as Postgres
    participant B as Bot do Telegram
    participant K as Worker

    U->>W: Gerar código
    W->>A: POST /telegram/codigo (cookie)
    A->>DB: telegram_codigo + expira em 10 min
    A-->>W: 123456 + link t.me/bot?start=123456
    U->>B: /start 123456
    K->>B: getUpdates (a cada 5 s)
    B-->>K: mensagem com o código
    K->>DB: confere o código e grava telegram_chat_id
    K->>B: "Pronto! Este Telegram está conectado"
    U->>W: Já mandei, atualizar
```

Detalhes (limite de tentativas, código expirado, chat que muda de conta) no
[ADR-0008](adr/0008-vinculo-do-telegram.md). O resumo diário por e-mail está no
[ADR-0009](adr/0009-resumo-diario-por-email.md).

## Banco de dados

```mermaid
erDiagram
    usuarios ||--o| perfis : "tem"
    usuarios ||--o{ alertas_enviados : "recebe"
    vagas ||--o{ alertas_enviados : "gera"

    vagas {
        int id PK
        string fonte
        string tipo "estagio | junior | edital"
        string titulo
        string empresa
        string cidade "Cidade - UF"
        bool remoto
        string url_canonica UK
        string chave_conteudo UK "sha256"
        datetime coletada_em
    }
    execucoes_coleta {
        int id PK
        string coletor
        datetime inicio
        datetime fim "vazio = travou"
        int novas
        int duplicadas
        string erro
    }
    usuarios {
        int id PK
        string email UK
        string senha_hash "argon2id"
        bigint telegram_chat_id UK
        string telegram_codigo UK
        datetime telegram_codigo_expira_em
    }
    perfis {
        int id PK
        int usuario_id FK, UK
        string_array palavras_chave "até 10"
        string cidade
        bool aceita_remoto
        string tipo
        bool ativo
    }
    alertas_enviados {
        int id PK
        int usuario_id FK
        int vaga_id FK
        datetime criado_em
        datetime telegram_enviado_em
        datetime email_enviado_em
    }
```

As migrations ficam em `backend/alembic/versions/` (0001 a 0007), em fila: cada uma
aponta para a anterior.

## Onde fica cada coisa

| Pasta | O quê |
|---|---|
| `backend/app/coletores/` | um arquivo por fonte, o `ClienteHttp` responsável e o registro |
| `backend/app/services/` | pipeline, normalização, dedup, matching, alertas, vínculo e resumo |
| `backend/app/notificacoes/` | clientes do Telegram e do e-mail (só falam com o mundo de fora) |
| `backend/app/worker/` | scheduler e os comandos `coletar` e `resumo` |
| `backend/app/api/routes/` | rotas da API (`/vagas`, `/stats`, `/auth`, `/perfil`, `/telegram`) |
| `frontend/src/app/` | páginas (`/vagas`, `/painel`, `/login`, `/cadastro`, `/perfil`) e Server Actions |
| `frontend/src/lib/` | único lugar que chama a API (um arquivo por assunto) |
| `frontend/e2e/` | teste de fumaça com Playwright |
