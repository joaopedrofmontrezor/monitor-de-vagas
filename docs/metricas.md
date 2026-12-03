# Métricas do Monitor de Vagas

Números medidos de verdade, para o README e para a apresentação. Cada linha diz
quando e como foi medida.

## Volume coletado

| Data | Fonte | Empresas/repos | Vagas no Brasil (lista) | Estágios gravados | Duração | Erros |
|---|---|---|---|---|---|---|
| 2026-11-27 | Greenhouse (#8) | 36 | não medido | 25 | 2 min 01 s | 0 |
| 2026-11-30 | GitHub (#13) | 2 repos, 4 chamadas | não se aplica | 0 (2 júnior) | não medido | 0 |
| 2026-12-01 | Greenhouse com júnior | 36 | não medido | 26 (+32 júnior) | não medido | 0 |

Como medir (depois do `make coletar` no banco local):

```sql
SELECT inicio, total_coletadas, novas, duplicadas, fim - inicio AS duracao, erro
FROM execucoes_coleta WHERE coletor = 'greenhouse' ORDER BY id DESC LIMIT 1;
```

```sql
SELECT empresa, count(*) FROM vagas WHERE fonte = 'greenhouse' GROUP BY empresa ORDER BY 2 DESC;
```

### Primeira coleta real (27/11/2026, 11h26 de Brasília)

Feita pelo worker do João ao subir (`execucoes_coleta.id = 1`): as 36 empresas
responderam, nenhum token deu erro (nem `gympass`, nem `stone`) e 25 estágios no
Brasil foram gravados. Só 8 das 36 empresas tinham estágio aberto:

| Empresa | Estágios |
|---|---|
| Inter Carreiras | 5 |
| BTG Pactual | 5 |
| Wildlife Studios | 5 |
| BEES | 4 |
| SumUp | 2 |
| Brex | 2 |
| C6 Bank | 1 |
| XP Inc. | 1 |

Uma segunda coleta 17 minutos depois (`make coletar`) trouxe as mesmas 25 vagas:
0 novas e 25 duplicadas, em 2,6 s, porque o cache em disco de 1 h do `ClienteHttp`
evitou as requisições. A deduplicação e o cache funcionaram como previsto.

A coluna "Vagas no Brasil (lista)" fica como "não medido": o coletor só grava os
estágios que passam no filtro, não o total de vagas no Brasil de cada quadro.

### Fonte B (GitHub) na primeira coleta real (30/11/2026, 17h30)

As 4 chamadas (2 labels em cada repositório) responderam 200 e trouxeram 2 vagas,
as duas novas e de nível júnior. O volume baixo é da fonte: o `frontendbr/vagas` tinha
19 issues abertas, quase todas sênior. A issue com as labels Estágio e Sênior ao mesmo
tempo foi descartada, como a regra do ADR-0003 manda.

### Júnior no Greenhouse (01/12/2026, 11h48)

Com `GREENHOUSE_INCLUIR_JUNIOR=true`, a coleta trouxe 58 vagas: 32 novas (todas
júnior) e 26 duplicadas (os estágios que já estavam no banco). O banco do João ficou
assim:

| Fonte | Tipo | Vagas |
|---|---|---|
| greenhouse | estágio | 26 |
| greenhouse | júnior | 32 |
| github | júnior | 2 |
| **Total** | | **60** (26 estágio, 34 júnior) |

Mais da metade das vagas é júnior. Elas aparecem com o selo "Júnior" na lista e só
viram alerta para quem escolhe "Júnior" no perfil: júnior nunca chega como estágio.

## Alertas

| Data | O quê | Resultado |
|---|---|---|
| 2026-12-01 | Teste real do bot (Lucas, #24) | 1 vaga nova x 1 perfil = 1 alerta, entregue no Telegram; a segunda coleta não repetiu |

## Fechamento da Sprint 2 (dia da demo)

Números do banco do João no dia da gravação do GIF:

| Data  |   Vagas | Estágio | Júnior | Usuários | Alertas | Coletas sem erro |
|----------|---|---|--------|---|---|---|
|2026-12-02| 65|      28|        37|      1 |       0 |        11|

```sql
SELECT tipo, count(*) FROM vagas GROUP BY tipo;
```

```sql
SELECT (SELECT count(*) FROM usuarios) AS usuarios, (SELECT count(*) FROM alertas_enviados) AS alertas;
```

```sql
SELECT count(*) FILTER (WHERE erro IS NULL AND fim IS NOT NULL) AS sem_erro, count(*) AS total FROM execucoes_coleta;
```

## Qualidade

| Data | Backend (pytest) | Front (Vitest) | E2E (Playwright) | Cobertura do backend |
|---|---|---|---|---|
| 2026-11-30 (começo da Sprint 2) | 250 | 40 | não havia | 97% |
| 2026-12-08 (fim da Sprint 2) | 489 | 113 | 1 fluxo | 97% |

## Observações

- O levantamento manual de 27/11 contou 40 "estágios" em 36 empresas, mas a conta
  pegava "Interna"/"Internos" (no BTG eram 9 estágios de verdade, não 11). O número
  oficial é o da tabela acima, com o filtro por palavra inteira do coletor.
- Estágio é sazonal: anote uma linha nova a cada medição em vez de sobrescrever.
- O nome da empresa vem do `company_name` da API quando ele existe; por isso aparece
  "Inter Carreiras" (nome do quadro) e não "Inter" (nome em `EMPRESAS_PADRAO`).
- 25 estágios é pouco para um painel com tendências: é o risco do ADR-0003. A fonte B
  rendeu pouco (2 vagas), e a mitigação que funcionou foi coletar também júnior. A
  próxima fonte candidata é o Lever.
