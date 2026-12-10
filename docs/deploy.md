# Deploy

Front na **Vercel**, API, worker e Postgres no **Render** (por quê: [ADR-0010](adr/0010-deploy.md)).
Siga na ordem: o front precisa do endereço da API, e o worker precisa do endereço do front.

## 1. Render: API, worker e banco

1. Crie uma conta em <https://render.com> entrando com o GitHub e dê acesso ao
   repositório `monitor-de-vagas`.
2. **New → Blueprint**, escolha o repositório e a branch `main`. O Render lê o
   [`render.yaml`](../render.yaml) e mostra três recursos: `monitor-vagas-db`,
   `monitor-vagas-api` e `monitor-vagas-worker`.
3. Ele pede os valores marcados com `sync: false`. Pode deixar o Telegram e o SMTP
   vazios por enquanto (seções 3 e 4); o worker sobe sem eles e só não manda alertas.
   Em `SITE_URL`, coloque qualquer coisa agora (ex.: `https://exemplo.com`); você troca
   no passo 2.5.
4. **Apply.** O worker usa o plano `starter`, que é pago: o Render pede um cartão.
   Sem worker não há coleta (veja "Sem gastar nada" no fim).
5. Espere a API ficar **Live** e abra `https://monitor-vagas-api.onrender.com/health`
   (o endereço exato está no topo da página do serviço). Deve aparecer
   `{"status":"ok","banco":"ok"}`. As migrations rodam sozinhas a cada deploy da API.
6. No log do worker, a primeira coleta começa logo depois de ele subir:
   procure por `greenhouse:` e `github:`.

## 2. Vercel: front

1. Crie uma conta em <https://vercel.com> com o GitHub.
2. **Add New → Project**, importe o repositório.
3. Em **Root Directory**, escolha `frontend`. O framework (Next.js) é detectado sozinho.
4. Em **Environment Variables**, crie `API_URL` com o endereço da API do passo 1.5,
   sem barra no fim (ex.: `https://monitor-vagas-api.onrender.com`).
5. **Deploy.** Quando terminar, copie o endereço do site (ex.:
   `https://monitor-de-vagas.vercel.app`) e, no Render, coloque-o em `SITE_URL` do
   worker (**Environment → Save, rebuild and deploy**). É o link "seu perfil" do e-mail.
6. Abra `/vagas`, `/painel` e `/cadastro` no endereço da Vercel. Se a API estava
   dormindo, a primeira página demora até cerca de 1 min.

## 3. Telegram (opcional)

1. No [@BotFather](https://t.me/BotFather), crie um bot **só para produção** (`/newbot`).
   Não use o bot de teste de ninguém: dois workers lendo o mesmo bot dão `409 Conflict`.
2. No Render, preencha o **mesmo** `TELEGRAM_BOT_TOKEN` na **API** e no **worker**, e
   `TELEGRAM_BOT_USUARIO` (sem `@`) na **API**. A API usa o token só para saber que o
   Telegram está ligado (sem ele, "Gerar código" responde 503); quem lê as mensagens do
   bot é só o worker.
3. Teste: crie uma conta no site, vá em **Perfil → Gerar código** e mande o `/start`.

## 4. E-mail de resumo (opcional)

Qualquer SMTP serve. Com o [Brevo](https://www.brevo.com) (plano grátis):

1. Crie a conta e, em **SMTP & API → SMTP**, gere uma chave SMTP.
2. Valide o endereço remetente em **Senders**.
3. No **worker** do Render, preencha:

| Variável | Valor |
|---|---|
| `SMTP_HOST` | `smtp-relay.brevo.com` |
| `SMTP_USUARIO` | o login SMTP que o Brevo mostra |
| `SMTP_SENHA` | a chave SMTP |
| `EMAIL_REMETENTE` | `Monitor de Vagas <endereco@validado.com>` |

`SMTP_PORTA=587` e `SMTP_STARTTLS=true` já vêm do `render.yaml`. O resumo sai todo dia
às 8 h de Brasília (`RESUMO_HORA`), só para quem teve alerta nas últimas 24 h.

## Banco sem prazo de validade

O Postgres free do Render **expira 30 dias depois de criado** (há mais 14 dias para
trocar de plano antes de os dados serem apagados). Para manter o projeto no ar:

- troque o plano do `monitor-vagas-db` no painel do Render; **ou**
- crie um Postgres em outro provedor (ex.: Neon ou Supabase), copie a connection string
  e cole em `DATABASE_URL` da API e do worker. Pode colar como veio
  (`postgres://...` ou `postgresql://...`): a API acerta o driver sozinha.

## Sem gastar nada

Dá para mostrar o site sem o worker: no Blueprint, desmarque o `monitor-vagas-worker`.
O site, o login e o painel funcionam, mas nenhuma vaga nova chega. Para ter vagas no
banco, rode a coleta uma vez do seu computador, apontando para o banco do Render
(use a **External Database URL** da página do banco), com o ambiente Python da
seção 6 do README ativo:

```powershell
cd backend
```

```powershell
$env:DATABASE_URL="COLE_A_EXTERNAL_DATABASE_URL_AQUI"; python -m app.worker.coletar
```

## Problemas comuns

- **"O Telegram não está configurado no servidor" ao clicar em "Gerar código"**: falta
  `TELEGRAM_BOT_TOKEN` na **API** (não basta no worker). Preencha e salve.
- **A API fica em "Deploy failed" com `JWT_SEGREDO precisa de 32+ caracteres`**: o
  segredo sumiu ou é curto. Em **Environment**, gere um com
  `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
- **O site mostra "Não foi possível falar com a API"**: confira `API_URL` na Vercel
  (com `https://` e sem barra no fim) e faça **Redeploy**: a variável só vale para
  deploys novos.
- **`409 Conflict` no log do worker**: outro processo está lendo o mesmo bot. Use um bot
  só para produção.
