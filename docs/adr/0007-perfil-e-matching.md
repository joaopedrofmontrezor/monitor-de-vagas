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
