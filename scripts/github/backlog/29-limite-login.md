---
numero: 29
titulo: "feat(auth): limite de tentativas de login"
responsavel: joao
labels: feat, backend, p1
pontos: 2
sprint: Sprint 3
---
## O que fazer
O ADR-0006 deixou como próximo passo: hoje dá para testar senhas sem limite em `POST /auth/login`, e com o site público isso vira problema.

- Contar falhas **por e-mail** (normalizado), em tabela no banco: a API roda em mais de um processo no futuro e a memória não serve
- Contar por IP não funciona sozinho: quem chama a API é o servidor do Next (ADR-0005), então o IP que a API vê é o da Vercel. Se quiser IP também, a Server Action precisa repassar o IP do navegador num cabeçalho que a API só aceita de quem tem um segredo compartilhado
- 5 falhas em 15 min → `429` com `Retry-After` e mensagem clara, **igual para e-mail que existe e que não existe** (não revelar cadastro)
- Login certo zera o contador
- Front: `errosDaResposta` em `src/lib/auth.ts` mostra a mensagem do 429
- Atualizar o ADR-0006

## Critérios de aceite
- [ ] Integração: 5 senhas erradas → a 6ª tentativa (mesmo com a senha certa) dá 429; depois da janela, entra
- [ ] Resposta do 429 idêntica para e-mail cadastrado e não cadastrado
- [ ] Vitest: formulário de login mostra a mensagem do 429

## Dependências
Nenhuma.
