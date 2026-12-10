---
numero: 33
titulo: "feat(auth): excluir conta e página de privacidade"
responsavel: joao
labels: feat, backend, frontend
pontos: 2
sprint: Sprint 3
---
## O que fazer
Com o site aberto ao público, guardamos e-mail, Telegram e preferências de pessoas de verdade. A LGPD dá a elas o direito de apagar os dados, e hoje não há como.

- API: `DELETE /auth/conta` pedindo a senha atual. Apaga o usuário; `perfis` e `alertas_enviados` já têm `ON DELETE CASCADE`. Apaga também o cookie
- Front: bloco "Excluir minha conta" no `/perfil` com confirmação de senha; depois volta para `/vagas`
- Página `/privacidade`: que dados guardamos, para quê, por quanto tempo e como apagar. Link no rodapé e no e-mail de resumo

## Critérios de aceite
- [ ] Integração: senha errada → 401 e nada é apagado; senha certa → usuário, perfil e alertas somem
- [ ] Vitest do bloco de exclusão
- [ ] A página `/privacidade` abre sem login

## Dependências
Nenhuma.
