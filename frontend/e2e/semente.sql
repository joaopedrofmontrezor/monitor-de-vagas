INSERT INTO vagas (fonte, tipo, titulo, empresa, cidade, remoto, descricao, url, url_canonica, chave_conteudo)
VALUES (
  'e2e',
  'estagio',
  'Estágio em Python (vaga do teste E2E)',
  'Empresa Fictícia do E2E',
  'São Paulo - SP',
  false,
  'Vaga criada pelo frontend/e2e/semente.sql para o teste de fumaça.',
  'https://exemplo.com/vagas/e2e-python',
  'https://exemplo.com/vagas/e2e-python',
  'e2e0000000000000000000000000000000000000000000000000000000000001'
)
ON CONFLICT DO NOTHING;
