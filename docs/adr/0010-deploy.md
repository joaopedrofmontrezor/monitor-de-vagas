# ADR-0010: Deploy na Vercel (front) e no Render (API, worker e banco)

- **Status:** aceito
- **Data:** 04/12/2026
- **Autor:** João Pedro

## Contexto

O MVP fechou as Sprints 1 e 2 rodando só no Docker Compose. O ADR-0001 já previa o
front na Vercel e a API no Render, cada um apontando para a sua subpasta do monorepo.
Faltava decidir como o worker, o banco, as migrations e os segredos entram em produção.

## Decisão

1. **Front na Vercel**, com *Root Directory* `frontend`. A única variável é `API_URL`,
   o endereço público da API. O navegador continua sem falar com a API (ADR-0005): quem
   chama a API são os Server Components e as Server Actions, então não há CORS.
2. **API, worker e Postgres no Render, descritos em `render.yaml`** (Blueprint). Os dois
   serviços usam o mesmo `backend/Dockerfile` que o CI já constrói; só muda o comando.
   Tudo fica na região `virginia`, a mais próxima do Brasil entre as do Render e perto
   da região padrão das funções da Vercel (`iad1`).
3. **As migrations rodam no comando de partida da API** (`alembic upgrade head && uvicorn
   ...`). Só a API migra, e o Render só troca para a versão nova se o `/health`
   responder. O `preDeployCommand` do Render resolveria isso melhor, mas não existe no
   plano free.
4. **A API se recusa a subir fora do ambiente local sem `JWT_SEGREDO` de 32+
   caracteres.** Antes ela subia e só dava erro 500 no primeiro login. No Render o
   segredo é gerado pelo próprio Blueprint (`generateValue`).
5. **`DATABASE_URL` aceita `postgres://` e `postgresql://`** e sempre vira
   `postgresql+psycopg://`. Assim dá para colar a URL de qualquer provedor (Render,
   Neon, Supabase) sem editar.
6. **Segredos ficam só nos painéis** (`sync: false` no Blueprint): token do bot, SMTP e
   `SITE_URL`. Nada disso vai para o git.
7. **E-mail por SMTP de verdade** (Brevo, Resend ou outro) na porta 587 com
   `SMTP_STARTTLS=true`, como previsto no ADR-0009. O Telegram continua por
   `getUpdates` (ADR-0008): com um único worker não há `409 Conflict`. O mesmo
   `TELEGRAM_BOT_TOKEN` vai na API e no worker: a API só precisa dele para liberar o
   "Gerar código" (sem ele, `POST /telegram/codigo` responde 503) e nunca lê o bot.
8. **Um teste confere o `render.yaml`** (`backend/tests/unit/test_render.py`): toda
   variável existe no `Settings`, cada serviço tem as que precisa, nenhum segredo tem
   valor no git e só a API roda migrations. O job do backend no CI roda quando o
   `render.yaml` muda.

## Consequências

- **O worker é pago.** O Render não tem plano free para background workers; o mínimo é
  o `starter`. Sem worker não há coleta, alerta nem resumo, só o site com as vagas que
  já estão no banco.
- **O Postgres free do Render expira 30 dias depois de criado** (mais 14 dias para
  trocar de plano antes de os dados serem apagados), tem 1 GB e não tem backup. Serve
  para a apresentação; para ficar no ar, troque o plano ou aponte `DATABASE_URL` para
  um Postgres externo.
- **A API free dorme quando fica sem acesso** e a primeira página depois disso demora
  até cerca de 1 min. O worker não depende da API, então a coleta não para.
- Como a API migra ao subir, uma migration que quebra derruba o deploy, mas a versão
  anterior continua no ar porque o health check não passa.

## Alternativas consideradas

- **Scheduler dentro da API (sem worker):** grátis, mas a API free dorme e levaria a
  coleta e o vínculo do Telegram junto. Também iria contra o ADR-0004.
- **Coleta por GitHub Actions agendado:** grátis para a coleta e para o resumo, mas o
  vínculo do Telegram precisa ler o bot a cada poucos segundos, o que não cabe num cron.
- **Tudo na Vercel:** a Vercel não roda processos longos como o worker nem hospeda o
  Postgres do jeito que o projeto usa.
- **Fly.io ou Railway:** também serviriam, mas o ADR-0001 já tinha escolhido o Render e
  o time conhece o painel.
