# ADR-0006: Autenticação com JWT em cookie httpOnly

- **Status:** aceito
- **Data:** 30/11/2026
- **Autor:** Vinicius (issues #18 e #19)

## Contexto

A Sprint 2 traz o perfil de cada usuário (#22), o matching (#24) e os alertas. Para
isso precisamos de conta, login e de uma forma de a API saber quem está chamando.
Requisitos da #18: senha com hash, JWT em cookie httpOnly, `get_usuario_atual` em
`api/deps.py`, 401 sem cookie e senha nunca em log nem em resposta.

Restrição herdada do ADR-0005: **o navegador nunca chama a API**. Quem chama é o
servidor do Next (Server Components e Server Actions), então não há CORS.

## Decisão

1. **Hash de senha com argon2id** (`argon2-cffi`, parâmetros padrão da biblioteca).
   É o algoritmo recomendado pela OWASP hoje; bcrypt também serviria, mas limita a
   senha a 72 bytes. Senha de 8 a 128 caracteres.
2. **Sessão = JWT assinado com HS256** (`pyjwt`), com `sub` (id do usuário), `iat` e
   `exp` (padrão 24 h, `SESSAO_HORAS`). A chave vem de `JWT_SEGREDO`. No ambiente
   `local`, sem a variável, usa uma chave fixa de desenvolvimento; fora dele, chave
   vazia ou com menos de 32 caracteres derruba a requisição de login com erro, de
   propósito (melhor falhar do que assinar com uma chave conhecida).
3. **O token vai num cookie `sessao`** `HttpOnly`, `SameSite=Lax`, `Path=/` e
   `Secure` fora do ambiente local. JavaScript da página não consegue lê-lo (protege
   contra XSS roubar a sessão) e `SameSite=Lax` barra o envio em POST vindo de outro
   site (CSRF).
4. **Rotas:** `POST /auth/cadastro` (201, não loga sozinho), `POST /auth/login`
   (200 + cookie), `POST /auth/logout` (204, apaga o cookie) e `GET /auth/eu` (quem
   está logado). Rotas protegidas usam `UsuarioAtual` (= `Depends(get_usuario_atual)`)
   de `api/deps.py`; nos testes de unidade de outras rotas, basta
   `app.dependency_overrides[get_usuario_atual] = lambda: usuario_falso`.
5. **Mensagens que não vazam informação:** login com e-mail inexistente e com senha
   errada devolvem o mesmo 401 ("E-mail ou senha incorretos"), e o caso do e-mail
   inexistente também calcula um hash, para o tempo de resposta não denunciar quem
   tem conta. O cadastro devolve 409 para e-mail repetido (o formulário precisa
   dizer isso; é o mesmo que quase todo site faz).
6. **422 sem eco do valor enviado.** O FastAPI devolve, por padrão, o `input` de
   cada campo inválido; com a senha, isso a colocaria na resposta. O handler em
   `app/api/erros.py` remove `input`, `ctx` e `url` de todo erro de validação.
7. **No front (#19):** a Server Action de login chama `POST /auth/login`, lê o
   `Set-Cookie` da resposta e grava o mesmo token num cookie `sessao` httpOnly do
   domínio do site. Nas chamadas autenticadas, o servidor do Next repassa esse cookie
   para a API no cabeçalho `Cookie`. O `proxy.ts` (antigo `middleware.ts` do Next)
   manda para `/login?proximo=...` quem abre `/perfil` sem o cookie.

## Consequências

- A API continua sem estado de sessão: não há tabela de sessões. Em troca, **o
  logout só apaga o cookie**; um token copiado antes continua valendo até expirar
  (24 h). Revogação (lista de tokens ou "versão da sessão" no usuário) fica como
  próximo passo.
- Trocar o `JWT_SEGREDO` desloga todo mundo, o que também serve de "botão de pânico".
- `usuarios.telegram_chat_id` já nasce na tabela (vazio), para o matching (#24) e o
  vínculo do Telegram (#25) não precisarem de outra migration.
- Sem limite de tentativas de login por enquanto (próximo passo: contar falhas por
  e-mail/IP).

## Alternativas consideradas

- **Token no corpo da resposta e guardado no `localStorage`:** mais simples de usar
  em SPA, mas qualquer XSS lê o token. O cookie httpOnly não tem esse risco.
- **Sessão no banco (tabela `sessoes`):** permite logout de verdade, mas é mais uma
  tabela e uma consulta por requisição. Para o MVP, o JWT com prazo curto basta.
- **Biblioteca pronta (fastapi-users, Auth.js no front):** resolveria mais coisas,
  mas esconde justamente o que queremos mostrar no portfólio e traz muita
  configuração para quatro rotas.
