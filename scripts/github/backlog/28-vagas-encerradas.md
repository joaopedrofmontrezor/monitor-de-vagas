---
numero: 28
titulo: "feat(dados): vagas encerradas saem da lista"
responsavel: joao
labels: feat, backend, coleta, p1
pontos: 3
sprint: Sprint 3
---
## O que fazer
Hoje uma vaga entra no banco e fica para sempre em `/vagas`, mesmo depois de a empresa fechar a vaga no Greenhouse ou de a issue ser fechada no GitHub. Com o site no ar por semanas, a lista vai encher de links mortos.

- Migration 0008: `vagas.encerrada_em` (timestamp, vazio = aberta) com índice
- No pipeline, **só quando a coleta de uma fonte termina sem erro** (nem `ColetaParcial`): as vagas daquela `fonte` que não vieram na coleta ganham `encerrada_em`; as que voltaram a aparecer têm o campo limpo. Coleta com erro não encerra nada (senão uma falha de rede "fecha" todas)
- `GET /vagas` esconde as encerradas por padrão
- `/stats`: manter os totais históricos e acrescentar `vagas_abertas` (cartão no painel)
- Registrar a regra num ADR curto (ou no ADR-0004)

## Critérios de aceite
- [ ] Integração: coleta 1 traz A e B, coleta 2 só A → B encerrada e fora do `/vagas`; coleta 3 traz B de novo → reaberta
- [ ] Integração: coleta com erro ou parcial não encerra nenhuma vaga
- [ ] Mudar `GREENHOUSE_EMPRESAS` não encerra vagas das empresas que saíram da lista sem aviso no log (documentar a escolha)
- [ ] Teste de migration continua verde

## Dependências
Nenhuma.
