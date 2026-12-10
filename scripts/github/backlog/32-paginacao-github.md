---
numero: 32
titulo: "feat(coletores): paginação no coletor do GitHub"
responsavel: joao
labels: feat, backend, coleta
pontos: 1
sprint: Sprint 3
---
## O que fazer
Próximo passo registrado no ADR-0003: o coletor do GitHub lê só a primeira página (100 issues por label). Se um repositório passar disso, as vagas mais antigas somem sem aviso, e com a 28 (vagas encerradas) elas passariam a ser marcadas como encerradas por engano.

- Seguir o cabeçalho `Link` (`rel="next"`) com limite de páginas (ex.: 5), respeitando o intervalo de 2 s do `ClienteHttp`
- Chegar no limite vira aviso no log e no `erro` da execução (`ColetaParcial`), para não encerrar vagas por engano

## Critérios de aceite
- [ ] Fixture com duas páginas e teste de que as duas são lidas
- [ ] Teste do limite de páginas
- [ ] Teste de contrato dos coletores continua verde

## Dependências
Fazer antes ou junto da 28.
