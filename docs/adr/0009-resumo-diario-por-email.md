# ADR-0009: Resumo diário por e-mail

- **Status:** aceito
- **Data:** 08/12/2026
- **Autor:** Vinicius (issue #20)

## Contexto

O Telegram avisa na hora, mas nem todo usuário conecta o bot, e um alerta que falhou no
Telegram não tem nova tentativa (ADR-0007, item 11). Um e-mail por dia com as vagas
compatíveis cobre os dois casos sem lotar a caixa de ninguém.

## Decisão

1. **A fonte do resumo é `alertas_enviados`**, a mesma tabela do Telegram: o e-mail não
   refaz o matching. Entram os alertas das **últimas 24 h** com `email_enviado_em`
   vazio, de perfis **ativos** (pausar o perfil também pausa o e-mail).
2. **Um e-mail por usuário**, com todas as vagas do dia (até 50; o resto vira "E mais N
   no site"), em texto e em HTML (`multipart/alternative`), com tudo escapado. Quem não
   tem alerta novo não recebe nada.
3. **`alertas_enviados.email_enviado_em`** (migration 0007) marca o que já foi no
   e-mail. A marcação é feita **depois** do envio, com commit por usuário. Rodar o
   resumo de novo no mesmo dia não repete nada. Se o envio falhar, o alerta continua
   pendente e entra no próximo resumo (se ainda estiver nas 24 h).
4. **SMTP puro (`smtplib`)**, sem biblioteca nova. `ClienteEmail` recebe a fábrica de
   conexão por parâmetro: os testes usam um SMTP falso e nunca abrem rede. Erro de SMTP
   vira `ErroEmail` sem a senha nem a mensagem do servidor.
5. **Job diário no worker** (`CronTrigger`, `RESUMO_HORA`, padrão 8 h, no horário de
   Brasília). Sem `SMTP_HOST` o job nem é criado. `python -m app.worker.resumo` manda
   o resumo na hora, para testar.
6. **Mailpit no compose** (`axllent/mailpit:v1.34`): o worker do Docker sempre fala com
   ele, e as mensagens aparecem em <http://localhost:8025>. Nenhum e-mail de teste chega
   a uma caixa de verdade.

## Consequências

- Se o worker cair entre o envio e o commit, aquele usuário recebe o resumo duas
  vezes. Para um e-mail por dia, é aceitável; o contrário (marcar antes) perderia o
  e-mail sem aviso.
- Se o worker ficar fora do ar no horário do resumo por mais de 1 h
  (`misfire_grace_time`), o resumo do dia não sai.
- Fora do ambiente local é preciso um SMTP de verdade (ex.: Brevo ou Resend, com
  `SMTP_STARTTLS=true`): fica para o deploy da Sprint 3.

## Próximos passos

- Link de descadastro só do e-mail (hoje a pessoa pausa o perfil inteiro).
- Preferência de horário por usuário.
- Mandar também os alertas que não saíram pelo Telegram há mais de 24 h.

## Alternativas consideradas

- **Serviço de e-mail com API (SendGrid, Resend):** melhor entregabilidade, mas prende
  o código a um fornecedor e exige conta já no ambiente local. Com SMTP, trocar de
  fornecedor é mudar o `.env`.
- **Um e-mail por vaga:** seria só um Telegram pior e encheria a caixa de entrada.
