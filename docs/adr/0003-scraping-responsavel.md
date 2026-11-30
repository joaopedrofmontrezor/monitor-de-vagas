# ADR-0003: Scraping responsável e escolha das fontes do MVP

- **Status:** aceito
- **Data:** 30/11/2026 (pesquisa feita em 25/11/2026)
- **Autor:** João Pedro (spike #5)

## Contexto

O MVP precisa de 2 fontes de vagas de estágio. O projeto se vende como "scraping
responsável", então a fonte tem que passar por quatro perguntas antes de qualquer
código: tem API pública ou RSS? O robots.txt permite? Os termos de uso permitem
coleta automatizada? O conteúdo é HTML estático ou depende de JavaScript?

## Fontes avaliadas

| Fonte | Acesso | robots.txt | Termos de uso | Estágio hoje | Veredito |
|---|---|---|---|---|---|
| [Greenhouse Job Board API](https://docs.greenhouse.io/job-board.html) (várias empresas) | API JSON pública, GET sem autenticação | não se aplica (API documentada) | documentada para as empresas montarem páginas de carreira; não encontramos restrição à leitura por terceiros | baixo e sazonal (0 em QuintoAndar, VTEX, Ebanx e iFood no dia da pesquisa) | **Fonte A** |
| Repositórios de vagas no GitHub ([frontendbr/vagas](https://github.com/frontendbr/vagas), [backend-br/vagas](https://github.com/backend-br/vagas)) | API REST do GitHub | não se aplica (API) | uso da API permitido; conteúdo público feito para divulgar vagas | baixo (0 abertas com label de estágio no dia), só TI | **Fonte B** |
| [Gupy](https://portal.gupy.io) | API JSON do portal (não documentada para terceiros) | libera tudo (`Disallow:` vazio) | proíbe "agregar, copiar ou duplicar partes" da plataforma ([termos](https://www.gupy.io/termos-de-uso-recrutamento-e-selecao-candidatos)) | alto | descartada |
| [Vagas.com](https://www.vagas.com.br) | HTML estático | bloqueia `/vagas/pesquisas` e `/api/` | proíbe reproduzir o conteúdo, total ou parcialmente (seção 12 dos [termos](https://www.vagas.com.br/candidatos/termos-de-uso)) | alto | descartada |
| [Nube](https://www.nube.com.br/estudantes/vagas) | lista montada por JavaScript | libera a área pública (só bloqueia `/gestor/`) | não encontrei os termos publicados | alto | adiada (precisa de Playwright e de checar os termos) |
| LinkedIn, Indeed | — | — | proíbem coleta automatizada | alto | descartadas de saída |

O padrão é claro: as fontes com mais vagas de estágio são justamente as que
proíbem agregação nos termos. Seguir o robots.txt não basta — a Gupy libera tudo
no robots.txt e proíbe nos termos.

## Decisão

1. **Fonte A (#8): Greenhouse Job Board API.** O coletor recebe uma lista de
   empresas (36 tokens levantados em 27/11, configurável por `GREENHOUSE_EMPRESAS`)
   e, para cada uma:
   - lista as vagas com `GET https://boards-api.greenhouse.io/v1/boards/{empresa}/jobs`,
     **sem** `content=true` (alguns quadros passam de 400 KB só com os títulos);
   - fica só com as vagas cujo título indica estágio (`estágio`, `estagiário(a)`,
     `intern`, `internship`, **como palavra inteira**, sem acento e sem maiúscula:
     "Auditoria Interna" e "Internalização" não contam) e cujo `location.name` está
     no Brasil (cita Brasil/Brazil ou é uma cidade da tabela da normalização);
   - busca o detalhe (`/jobs/{id}`, com a descrição) só dessas vagas. Detalhe com
     404 = vaga saiu do ar, é ignorada; outro erro mantém a vaga sem descrição.
   - Token que responde 404 (empresa trocou o nome, como `wellhub` → `gympass`) vira
     erro em `execucoes_coleta.erro`, sem parar as outras empresas.
2. **Fonte B (#13): repositórios de vagas do GitHub** (`app/coletores/github.py`,
   `nome="github"`, a cada 6 h), via
   `GET https://api.github.com/repos/{dono}/{repo}/issues?state=open&labels=...&per_page=100`,
   uma chamada por label: `Estágio` e `Júnior` no frontendbr, `Estagiário` e `Júnior`
   no backend-br (nomes da taxonomia do backend-br, conferidos em 30/11). São 4
   requisições a cada 6 h, longe do limite de 60/h sem token.
   - **O título manda, a label só desempata.** O nível vem primeiro do título
     (`estágio`/`intern` → estágio; `júnior`/`jr` → júnior; `pleno`, `sênior`, `lead`...
     → descartada). Só quando o título não diz o nível é que a label conta, e label
     de nível acima (Pleno, Sênior, Especialista) junto com a de estágio descarta a
     vaga (vimos issue com "Estágio" e "Sênior" ao mesmo tempo).
   - Título no formato da comunidade, `[Local] Cargo na Empresa`: o que está entre
     colchetes vira o local (a normalização trata "Remoto", "Híbrido/Curitiba"...), e
     a empresa sai de um ` na `, ` no ` ou ` @ ` no fim, só se começar com maiúscula
     e tiver até 5 palavras; senão fica vazia. Heurística: "Estágio na Área de Dados"
     sairia com empresa "Área de Dados".
   - Pull requests (a API de issues também os devolve) são ignorados; a mesma issue
     com as duas labels entra uma vez. O autor da issue não é lido.
   - Só a primeira página (100 issues por label). Paginação fica como próximo passo.
   - Limite (403/429) ou repositório 404 viram erro em `execucoes_coleta.erro` via
     `ColetaParcial`, sem perder o que as outras labels trouxeram.
   - A dedup entre fontes funciona pela `chave_conteudo`: a mesma vaga do BTG no
     Greenhouse e numa issue entra uma vez só (teste de integração).
3. As duas são API. O BeautifulSoup continua no projeto para limpar o HTML das
   descrições (o Greenhouse manda HTML). Coletor de HTML com Playwright (Nube, por
   exemplo) fica para depois do MVP, e só depois de ler os termos.

### Regras de coleta (valem para todo coletor)

- Sempre pelo cliente compartilhado `coletores/http.py` (#6): User-Agent
  `MonitorDeVagas/0.1 (+https://github.com/joaopedrofmontrezor/monitor-de-vagas)`,
  timeout, no máximo 1 requisição a cada 2 s por domínio, retry com espera e cache.
- Intervalo mínimo entre coletas da mesma fonte: 6 horas.
- GitHub sem token aceita 60 requisições por hora: sobra, com 2 repositórios a cada 6 h.
- Testes nunca acessam a rede: usam respostas salvas em `backend/tests/fixtures/`.
- Guardamos só dados da vaga. Nada de dados pessoais de quem publicou (no GitHub,
  o autor da issue não é salvo).

## Consequências

- **Risco principal: pouco volume de estágio.** Programas de estágio são sazonais.
  Mitigação na #8: montar a lista de empresas do Greenhouse com as que têm programa
  de estágio aberto na semana (buscar `job-boards.greenhouse.io estágio`) e anotar o
  volume coletado em `docs/metricas.md`. Se a demo de sexta ficar sem vaga de
  estágio, o filtro de título vira configurável e a demo roda com "júnior" incluso,
  dizendo isso abertamente.
  **Aplicada na rodada 4 (30/11)**, porque a primeira coleta trouxe só 25 estágios em
  36 empresas: as vagas ganharam o tipo `junior` (ao lado de `estagio` e `edital`,
  com migration), o site mostra o selo "Júnior" e o perfil escolhe o tipo, então
  ninguém recebe vaga júnior achando que é estágio. A fonte B traz júnior por padrão;
  no Greenhouse é opcional (`GREENHOUSE_INCLUIR_JUNIOR=true`, desligado por padrão).
- Locais vêm em formatos bem diferentes nas fontes. Os exemplos reais
  ("Osasco, Sao Paulo, Brazil", "Híbrido em São Paulo/SP", "Curitiba | On-site",
  "Remote in Buenos Aires") viraram os casos de teste da #7, em
  `backend/tests/unit/test_normalizacao.py`.
- Nos repositórios do GitHub as labels nem sempre batem com o texto (vaga "[HÍBRIDO]"
  com label "Presencial", vagas de pleno marcadas também como estágio). O coletor B
  precisa confiar mais no título e no corpo do que nas labels.

## Alternativas consideradas

- **Gupy ou Vagas.com mesmo assim:** dariam volume, mas contrariam os termos de uso.
  Para um projeto que se apresenta como scraping responsável, seria o pior exemplo
  possível em entrevista.
- **Lever Postings API** (`api.lever.co/v0/postings/{empresa}`): mesma ideia do
  Greenhouse e também pública. Fica como terceira fonte se o volume do Greenhouse
  for baixo demais.
