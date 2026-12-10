---
numero: 27
titulo: "feat(vagas): filtro de nível (estágio ou júnior) na lista"
responsavel: joao
labels: feat, backend, frontend, p1
pontos: 2
sprint: Sprint 3
---
## O que fazer
Desde a #48 o banco tem mais vagas júnior do que estágio (`docs/metricas.md`), mas a lista mistura as duas e não deixa filtrar. A página ainda se chama "Vagas de estágio".

- API: `GET /vagas?tipo=estagio|junior` (valor fora de `TIPOS_VAGA` dá 422), em `FiltroVagas` e `_condicoes` de `app/repositories/vagas.py`
- Front: campo "Nível" no `FormularioFiltros` (Todos, Estágio, Júnior), lido e escrito por `lerFiltros`/`paraParametros` em `src/lib/filtros.ts` e mantido na paginação
- Trocar o título da página `/vagas` e a `description` do `layout.tsx` para falar de estágio e júnior

## Critérios de aceite
- [ ] Teste unitário da rota (422 com tipo inválido) e de integração do repositório (filtra certo combinado com `q`, `cidade` e `remoto`)
- [ ] Vitest: `lerFiltros`/`paraParametros` com `tipo`, `FormularioFiltros` e links da `Paginacao` mantendo o filtro
- [ ] `temFiltro` considera o `tipo` (mensagem de "nenhuma vaga com esses filtros")

## Dependências
Nenhuma.
