import { ErroApi, urlDaApi } from "@/lib/api";
import { COOKIE_SESSAO, lerCookieDaSessao, type CookieDaApi } from "@/lib/sessao";
import type { ErrosDoFormulario, Usuario } from "@/types/usuario";

export const TAMANHO_MINIMO_SENHA = 8;
export const TAMANHO_MAXIMO_SENHA = 128;

type Opcoes = {
  baseUrl?: string;
  fetch?: typeof fetch;
};

export type ResultadoCadastro = { ok: true } | { ok: false; erros: ErrosDoFormulario };
export type ResultadoLogin =
  | { ok: true; sessao: CookieDaApi }
  | { ok: false; erros: ErrosDoFormulario };

type DadosCadastro = {
  email: string;
  senha: string;
  confirmacao: string;
};

const SEM_CONEXAO = "Não foi possível falar com a API. Ela está no ar?";
const MENSAGENS_DE_CAMPO: Record<string, Record<string, string>> = {
  cadastro: {
    email: "Informe um e-mail válido.",
    senha: `A senha precisa ter de ${TAMANHO_MINIMO_SENHA} a ${TAMANHO_MAXIMO_SENHA} caracteres.`,
  },
  login: {
    email: "Informe um e-mail válido.",
    senha: "Informe a senha.",
  },
};

export function validarCadastro({ email, senha, confirmacao }: DadosCadastro): ErrosDoFormulario {
  const erros: ErrosDoFormulario = {};
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim())) {
    erros.email = MENSAGENS_DE_CAMPO.cadastro.email;
  }
  if (senha.length < TAMANHO_MINIMO_SENHA || senha.length > TAMANHO_MAXIMO_SENHA) {
    erros.senha = MENSAGENS_DE_CAMPO.cadastro.senha;
  }
  if (!erros.senha && senha !== confirmacao) {
    erros.confirmacao = "As senhas não são iguais.";
  }
  return erros;
}

export function temErros(erros: ErrosDoFormulario): boolean {
  return Object.values(erros).some(Boolean);
}

export async function errosDaResposta(
  resposta: Response,
  formulario: "cadastro" | "login",
): Promise<ErrosDoFormulario> {
  const corpo = (await resposta.json().catch(() => null)) as { detail?: unknown } | null;
  const detalhe = corpo?.detail;
  if (resposta.status === 422 && Array.isArray(detalhe)) {
    const erros: ErrosDoFormulario = {};
    for (const item of detalhe as { loc?: unknown[] }[]) {
      const campo = item.loc?.at(-1);
      if (campo === "email" || campo === "senha") {
        erros[campo] = MENSAGENS_DE_CAMPO[formulario][campo];
      }
    }
    if (temErros(erros)) return erros;
  }
  if (resposta.status === 409 && typeof detalhe === "string") return { email: detalhe };
  if (resposta.status === 401 && typeof detalhe === "string") return { geral: detalhe };
  return { geral: `A API respondeu com erro ${resposta.status}. Tente de novo.` };
}

async function postar(caminho: string, corpo: unknown, opcoes: Opcoes): Promise<Response | null> {
  const buscar = opcoes.fetch ?? fetch;
  try {
    return await buscar(`${opcoes.baseUrl ?? urlDaApi()}${caminho}`, {
      method: "POST",
      cache: "no-store",
      headers: { Accept: "application/json", "Content-Type": "application/json" },
      body: JSON.stringify(corpo),
    });
  } catch {
    return null;
  }
}

export async function cadastrar(
  email: string,
  senha: string,
  opcoes: Opcoes = {},
): Promise<ResultadoCadastro> {
  const resposta = await postar("/auth/cadastro", { email, senha }, opcoes);
  if (!resposta) return { ok: false, erros: { geral: SEM_CONEXAO } };
  if (resposta.status === 201) return { ok: true };
  return { ok: false, erros: await errosDaResposta(resposta, "cadastro") };
}

export async function entrar(
  email: string,
  senha: string,
  opcoes: Opcoes = {},
): Promise<ResultadoLogin> {
  const resposta = await postar("/auth/login", { email, senha }, opcoes);
  if (!resposta) return { ok: false, erros: { geral: SEM_CONEXAO } };
  if (!resposta.ok) return { ok: false, erros: await errosDaResposta(resposta, "login") };
  const sessao = lerCookieDaSessao(resposta.headers.getSetCookie());
  if (!sessao) return { ok: false, erros: { geral: "A API não devolveu a sessão." } };
  return { ok: true, sessao };
}

export async function sair(token: string, opcoes: Opcoes = {}): Promise<void> {
  const buscar = opcoes.fetch ?? fetch;
  try {
    await buscar(`${opcoes.baseUrl ?? urlDaApi()}/auth/logout`, {
      method: "POST",
      cache: "no-store",
      headers: { Cookie: `${COOKIE_SESSAO}=${token}` },
    });
  } catch {
    return;
  }
}

export async function usuarioAtual(token: string, opcoes: Opcoes = {}): Promise<Usuario | null> {
  const buscar = opcoes.fetch ?? fetch;
  let resposta: Response;
  try {
    resposta = await buscar(`${opcoes.baseUrl ?? urlDaApi()}/auth/eu`, {
      cache: "no-store",
      headers: { Accept: "application/json", Cookie: `${COOKIE_SESSAO}=${token}` },
    });
  } catch {
    throw new ErroApi(SEM_CONEXAO);
  }
  if (resposta.status === 401) return null;
  if (!resposta.ok) {
    throw new ErroApi(`A API respondeu com erro ${resposta.status}.`, resposta.status);
  }
  return (await resposta.json()) as Usuario;
}
