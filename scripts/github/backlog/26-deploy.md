---
numero: 26
titulo: "chore(infra): deploy na Vercel e no Render"
responsavel: joao
labels: chore, infra, p0
pontos: 3
sprint: Sprint 3
---
## O que fazer
O trabalho já começou no branch `claude/friendly-heisenberg-6aa7qw` (2 commits, sem PR): `render.yaml`, `docs/deploy.md`, ADR-0010, `DATABASE_URL` aceitando `postgres://` e a API se recusando a subir fora do local sem `JWT_SEGREDO`.

- Atualizar o branch com a `main` e abrir o PR
- **Corrigir antes do merge:** o `render.yaml` só passa `TELEGRAM_BOT_TOKEN` para o worker, mas a rota `POST /telegram/codigo` da API responde 503 sem ele (`backend/app/api/routes/telegram.py`). Adicionar `TELEGRAM_BOT_TOKEN` (`sync: false`) também na API e acertar a seção 3 do `docs/deploy.md`
- Criar o Blueprint no Render (API, worker e Postgres) e o projeto na Vercel (*Root Directory* `frontend`, variável `API_URL`)
- Bot do Telegram só para produção e SMTP de verdade (Brevo) no worker
- Atualizar o status do README com o endereço público

## Critérios de aceite
- [ ] `https://<api>/health` responde `{"status":"ok","banco":"ok"}`
- [ ] Na Vercel: `/vagas`, `/painel`, `/cadastro`, `/login` e `/perfil` funcionam
- [ ] O log do worker mostra a primeira coleta do `greenhouse` e do `github`
- [ ] Gerar código no `/perfil` de produção funciona (não volta 503) e o `/start` conecta a conta
- [ ] `make resumo` equivalente em produção entrega o e-mail numa caixa de verdade
- [ ] Custos (worker `starter` pago, Postgres free expira em 30 dias) conferidos com o time

## Dependências
Nenhuma. Bloqueia a 31 (monitoramento) e a 34 (métricas de produção).
