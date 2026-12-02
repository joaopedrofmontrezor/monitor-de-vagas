# Teste de fumaça (E2E)

Um teste só (`fumaca.spec.ts`), com navegador de verdade: cria uma conta, entra, salva
o perfil e acha na lista a vaga semeada por `semente.sql`. Ele não testa regras
(isso os testes de unidade e de integração já fazem): ele prova que front, API e banco
conversam.

No CI ele roda no job `e2e` sempre que o PR mexe em `frontend/`, `backend/` ou na
infra. Se falhar, o job sobe o artefato `playwright-falha` com o print da tela, o
relatório HTML e o `trace.zip` (abra em <https://trace.playwright.dev>, arrastando o
arquivo). O log da API aparece no passo "log da API".

## Rodar no seu computador (PowerShell)

Na raiz do repositório, com o Docker Desktop aberto:

```powershell
docker compose up -d --build db api
```

```powershell
docker compose exec -T api alembic upgrade head
```

```powershell
Get-Content frontend\e2e\semente.sql | docker compose exec -T db psql -U monitor -d monitor_vagas
```

A semente pode rodar quantas vezes quiser (`ON CONFLICT DO NOTHING`). Depois, na pasta
`frontend`:

```powershell
cd frontend
```

```powershell
npx playwright install chromium
```

```powershell
npm run e2e
```

O Playwright faz o `npm run build` e sobe o front na porta 3100 sozinho (demora uns
30 s na primeira vez). Para ver o navegador trabalhando, use `npm run e2e -- --headed`.
Para rodar contra um front que já está de pé, passe o endereço:
`$env:E2E_URL="http://localhost:3001"; npm run e2e`.

O teste cria uma conta nova a cada execução (`e2e-<número>@exemplo.com`) no banco do
app. Para apagar essas contas:

```powershell
docker compose exec db psql -U monitor -d monitor_vagas -c "DELETE FROM usuarios WHERE email LIKE 'e2e-%@exemplo.com'"
```
