---
numero: 30
titulo: "feat(notificacoes): reenvio dos alertas que falharam no Telegram"
responsavel: joao
labels: feat, backend, notificacoes
pontos: 2
sprint: Sprint 3
---
## O que fazer
Próximo passo do ADR-0007 (item 11) e do ADR-0009: hoje, se o Telegram falha, o alerta fica com `telegram_enviado_em` vazio e nunca é reenviado. E quem bloqueia o bot continua com `telegram_chat_id`, então cada vaga nova gera uma falha.

- Job novo no worker (ex.: a cada 30 min) que reenvia os alertas sem `telegram_enviado_em` das últimas 24 h, para quem tem Telegram conectado e perfil ativo, com limite de tentativas por alerta (coluna nova ou janela de tempo)
- `ErroTelegram` passa a guardar o status HTTP. Resposta `403` ("bot was blocked by the user") ou `400` com "chat not found" desconecta o Telegram da conta (`telegram_chat_id = NULL`) e para de tentar
- Logar quantos foram reenviados e quantos desconectados

## Critérios de aceite
- [ ] Unitário com o cliente do Telegram mockado: falha 500 → reenviado no job seguinte; 403 → conta desconectada e nada mais é enviado para ela
- [ ] Integração: alerta com mais de 24 h não é reenviado; alerta já enviado não repete
- [ ] O `/perfil` mostra "Telegram desconectado" depois do 403 (já funciona pelo `telegram_vinculado`)

## Dependências
Nenhuma.
