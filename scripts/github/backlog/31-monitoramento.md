---
numero: 31
titulo: "chore(infra): monitoramento da API e do worker em produção"
responsavel: joao
labels: chore, infra, backend
pontos: 1
sprint: Sprint 3
---
## O que fazer
Em produção ninguém olha o log do worker. Se ele travar ou a coleta começar a falhar, o site continua no ar com vagas velhas e ninguém fica sabendo.

- `GET /health/worker`: 200 se a última coleta terminada (`execucoes_coleta.fim`) tem menos de 2 × o intervalo dos coletores + 1 h; senão 503 com a data da última. **Não mexer no `/health`**: o Render usa ele para liberar o deploy, e coleta atrasada não pode derrubar a API
- Monitor externo grátis (UptimeRobot ou parecido) em `/health` e `/health/worker`, com aviso por e-mail para o time
- Seção "Monitoramento" no `docs/deploy.md`

## Critérios de aceite
- [ ] Testes do `/health/worker`: sem coleta, coleta recente, coleta atrasada
- [ ] Monitor configurado e com o aviso testado (derrubar o worker por alguns minutos)

## Dependências
Depende da 26 (deploy).
