# ADR-0008: Vínculo do Telegram por código de 6 dígitos

- **Status:** aceito
- **Data:** 07/12/2026
- **Autor:** Lucas (issue #25)

## Contexto

O alerta da #24 só sai pelo Telegram quando o usuário tem `telegram_chat_id`. O bot não
sabe quem é a pessoa no site, e o site não sabe o `chat_id` dela. Precisamos ligar os
dois sem pedir para ninguém copiar um número que só o Telegram mostra.

## Decisão

1. **O site gera um código de 6 dígitos que vale 10 minutos** (`POST /telegram/codigo`,
   só logado). Ele fica em `usuarios.telegram_codigo` (UNIQUE) com
   `telegram_codigo_expira_em`. Gerar de novo troca o código anterior. Códigos expirados
   são limpos sempre que alguém gera um novo, então o mesmo número pode voltar a ser
   sorteado depois. O sorteio usa `secrets` e tenta de novo se o número estiver em uso.
2. **A pessoa manda `/start 123456` para o bot.** Se `TELEGRAM_BOT_USUARIO` estiver
   configurado, a API também devolve o link `https://t.me/<bot>?start=123456`: o
   Telegram abre o bot e o botão "Começar" já manda o comando com o código. Aceitamos
   também o código sozinho (`123456`) e `/start@NomeDoBot 123456`.
3. **O worker lê as mensagens com `getUpdates` (polling) a cada 5 s**
   (`TELEGRAM_INTERVALO_SEGUNDOS`), num job do mesmo `BlockingScheduler` dos coletores.
   Polling não precisa de URL pública nem HTTPS, o que serve para o ambiente local e
   para o deploy da Sprint 3. Sem `TELEGRAM_BOT_TOKEN`, o job nem é criado.
4. **O `offset` fica na memória do worker.** Cada leitura manda `offset = último
   update_id + 1`, o que confirma para o Telegram as mensagens já lidas. Se o worker
   reiniciar, o Telegram reenvia o que não foi confirmado (guarda até 24 h); o código
   já usado vira "não achei esse código", o que é inofensivo.
5. **Respostas claras no bot:** vinculado, código expirado, código não encontrado,
   mensagem sem código (instruções) e muitas tentativas. Só chats privados são lidos.
6. **Limite de tentativas:** 5 códigos errados em 10 minutos bloqueiam aquele chat por
   10 minutos. Com 1 milhão de códigos e 10 minutos de validade, adivinhar o código de
   outra pessoa fica impraticável. O contador mora na memória do worker (zera se ele
   reiniciar), o que basta para um worker só.
7. **Um chat pertence a uma conta só** (`telegram_chat_id` já é UNIQUE). Se o chat já
   estava em outra conta, ele passa para a conta nova: quem mandou o código provou que
   controla o chat e a conta nova. Isso evita ficar preso numa conta de teste antiga.
8. **`DELETE /telegram`** desconecta (apaga `chat_id` e código). `GET /auth/eu` já diz
   se a conta está conectada (`telegram_vinculado`).
9. Cada integrante continua com o próprio bot de teste: dois workers lendo
   `getUpdates` do mesmo bot recebem `409 Conflict`. O bot do João é o da demo e do
   deploy.

## Consequências

- O vínculo leva até 5 s para aparecer; a tela de perfil (#23) tem um botão para
  atualizar.
- Com mais de um worker, o `offset` e o limite de tentativas em memória deixam de
  servir: aí entra webhook ou Redis (próximo passo, junto com o Celery).

## Alternativas consideradas

- **Webhook:** resposta na hora, mas exige URL pública com HTTPS, inclusive para
  testar localmente (ngrok). Fica para quando houver deploy estável.
- **Pedir o `chat_id` para a pessoa:** ela teria de descobrir o número com outro bot.
  Ruim de explicar e fácil de errar.
- **Código guardado com hash:** um código de 10 minutos com limite de tentativas não
  justifica o custo agora; o banco já é a parte mais protegida.
