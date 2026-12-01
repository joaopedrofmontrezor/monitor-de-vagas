# ADR-0007: Perfil de busca e matching por regras

- **Status:** aceito
- **Data:** 30/11/2026
- **Autor:** Lucas (issues #22 e #24)

## Contexto

Cada usuário diz o que procura e o sistema avisa quando chega vaga compatível. A
regra de matching foi decidida no planejamento: tipo igual; cidade igual ou vaga
remota com o perfil aceitando remoto; pelo menos uma palavra-chave (palavra inteira,
sem acento) no título ou na descrição. Esta ADR registra como o perfil é guardado
para essa regra funcionar.

## Decisão: perfil (#22)

1. **Um perfil por usuário** (`perfis.usuario_id` UNIQUE, apagado junto com o
   usuário). `GET /perfil` e `PUT /perfil` só enxergam o usuário do cookie: não
   existe id na URL, então não há como pedir o perfil de outra pessoa.
2. **`GET` de quem nunca salvou devolve os padrões com `configurado: false`**, em vez
   de 404. O formulário (#23) abre sempre do mesmo jeito.
3. **`PUT` cria ou substitui o perfil inteiro** (não é PATCH): o formulário sempre
   manda todos os campos, e a API fica com um caminho só.
4. **Palavras-chave em `ARRAY(varchar(40))` do Postgres**, até 10. Espaços sobrando
   saem e repetidas (ignorando maiúsculas e acentos) são removidas na entrada, para o
   matching não fazer trabalho dobrado. Sem palavra-chave o perfil é salvo, mas não
   recebe alerta.
5. **A cidade é normalizada ao salvar**, com a mesma `normalizar_cidade()` das vagas
   ("sp" → "São Paulo - SP"). Assim o matching compara texto igual com igual. Cidade
   que a normalização não reconhece como local ("a definir") vira vazio.
6. **Tipo** usa a mesma lista das vagas (`estagio`, `junior`, `edital`) e também tem
   CHECK no banco.

## Decisão: matching e alertas (#24)

7. **`vaga_combina(vaga, perfil)` é uma função pura** em `services/matching.py`, que
   recebe qualquer objeto com os campos certos (Protocols). Os testes usam dataclasses
   simples, sem banco. A regra:
   - **tipo** igual;
   - **local:** vaga remota e perfil que aceita remoto, **ou** cidade igual (as duas já
     normalizadas, comparadas sem acento e sem maiúscula). Perfil **sem cidade** aceita
     qualquer vaga presencial/híbrida, e as remotas só se aceitar remoto;
   - **palavra-chave:** pelo menos uma aparece no título ou na descrição, sem acento,
     sem maiúscula e **como palavra inteira**. "Palavra inteira" = não pode ter letra ou
     número colado antes ou depois, o que funciona também para "node.js" e "c#"
     (o `\b` do regex falharia com símbolo). "java" não casa com "javascript".
     Limite conhecido: a palavra "c" casa com "C#", porque `#` não é letra.
8. **O matching roda só sobre as vagas novas** de cada coleta
   (`ResultadoColeta.ids_novos`, ADR-0004), logo depois do pipeline: no job do worker
   e no `make coletar`. Os perfis considerados são os ativos com ao menos uma
   palavra-chave. Volume do MVP (dezenas de vagas x poucos usuários): dois laços em
   Python bastam; nada de SQL para o matching.
9. **`alertas_enviados` (UNIQUE `usuario_id, vaga_id`) é gravado antes do envio**, com
   `INSERT ... ON CONFLICT DO NOTHING RETURNING id`. Só manda para o Telegram quem
   acabou de entrar na tabela, então rodar o pipeline (ou o matching) de novo nunca
   repete alerta. Cada alerta tem o commit feito antes do envio (e outro depois, para
   o `telegram_enviado_em`): se o worker cair no meio, o que já foi enviado está
   registrado.
10. **O alerta é gravado mesmo sem Telegram** (usuário sem `telegram_chat_id`, que só
   chega com a #25, ou `TELEGRAM_BOT_TOKEN` vazio). A tabela é a fonte do e-mail
   diário (#20) e do total de alertas no `/stats` (#15). `telegram_enviado_em` diz se
   a mensagem saiu.
11. **Falha no Telegram não para nada:** é contada, vai para o log, e o alerta fica com
   `telegram_enviado_em` vazio. Não há nova tentativa automática (próximo passo: o
   worker reenviar os alertas sem `telegram_enviado_em` das últimas horas). Erro ao
   gerar os alertas também não derruba o worker.

## Consequências

- Mudar a regra de matching é mexer numa função pura com mais de 25 casos de teste.
- Alerta perdido por falha do Telegram aparece no e-mail diário (#20), que lê a tabela.
- Quando houver muitos usuários, o laço vira consulta (filtrar perfis por tipo e
  cidade no SQL e só testar palavra-chave em Python).

## Alternativas consideradas

- **Busca textual do Postgres (`tsvector`) para as palavras-chave:** mais poderosa
  (radicais, ranking), mas "dados" casaria com "dado" e o comportamento fica difícil
  de explicar ao usuário. Regra simples e previsível primeiro.
- **Gravar o alerta só depois de enviar:** se o envio der certo e a gravação falhar,
  o usuário recebe de novo na próxima vez. Gravar antes troca isso por "no pior caso,
  um alerta não sai pelo Telegram", que o e-mail diário cobre.
