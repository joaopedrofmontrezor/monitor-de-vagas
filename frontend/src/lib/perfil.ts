import { ErroApi, urlDaApi } from "@/lib/api";
import { COOKIE_SESSAO } from "@/lib/sessao";
import type { DadosDoPerfil, ErrosDoPerfil, Perfil, TipoDeVaga } from "@/types/perfil";

export const MAX_PALAVRAS = 10;
export const TAMANHO_MAXIMO_PALAVRA = 40;
export const TAMANHO_MAXIMO_CIDADE = 120;

type Opcoes = {
  baseUrl?: string;
  fetch?: typeof fetch;
};

export type ResultadoSalvar =
  | { ok: true; perfil: Perfil }
  | { ok: false; sessaoExpirada?: boolean; erros: ErrosDoPerfil };

const SEM_CONEXAO = "Não foi possível falar com a API. Ela está no ar?";
const TIPOS: TipoDeVaga[] = ["estagio", "junior", "edital"];
const MENSAGENS: Required<Omit<ErrosDoPerfil, "geral">> = {
  palavras_chave: `Use até ${MAX_PALAVRAS} palavras-chave de até ${TAMANHO_MAXIMO_PALAVRA} caracteres.`,
  cidade: `A cidade pode ter até ${TAMANHO_MAXIMO_CIDADE} caracteres.`,
  tipo: "Escolha estágio ou júnior.",
};

export function semAcento(texto: string): string {
  return texto.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase().trim();
}

export function limparPalavra(texto: string): string {
  return texto.replace(/\s+/g, " ").trim();
}

export function jaTem(palavras: string[], nova: string): boolean {
  const chave = semAcento(nova);
  return palavras.some((palavra) => semAcento(palavra) === chave);
}

export function paraDados(perfil: Perfil): DadosDoPerfil {
  return {
    area: perfil.area,
    palavras_chave: perfil.palavras_chave,
    cidade: perfil.cidade,
    aceita_remoto: perfil.aceita_remoto,
    tipo: perfil.tipo,
    ativo: perfil.ativo,
  };
}

export function dadosDoFormulario(formulario: FormData): DadosDoPerfil {
  const tipo = formulario.get("tipo");
  const cidade = limparPalavra(String(formulario.get("cidade") ?? ""));
  const area = limparPalavra(String(formulario.get("area") ?? ""));
  return {
    palavras_chave: formulario
      .getAll("palavras_chave")
      .map((valor) => limparPalavra(String(valor)))
      .filter(Boolean),
    cidade: cidade || null,
    area: area || null,
    aceita_remoto: formulario.get("aceita_remoto") === "on",
    ativo: formulario.get("ativo") === "on",
    tipo: TIPOS.includes(tipo as TipoDeVaga) ? (tipo as TipoDeVaga) : "estagio",
  };
}

export function validarPerfil(dados: DadosDoPerfil): ErrosDoPerfil {
  const erros: ErrosDoPerfil = {};
  if (
    dados.palavras_chave.length > MAX_PALAVRAS ||
    dados.palavras_chave.some((palavra) => palavra.length > TAMANHO_MAXIMO_PALAVRA)
  ) {
    erros.palavras_chave = MENSAGENS.palavras_chave;
  }
  if ((dados.cidade ?? "").length > TAMANHO_MAXIMO_CIDADE) erros.cidade = MENSAGENS.cidade;
  return erros;
}

export async function errosDoPerfil(resposta: Response): Promise<ErrosDoPerfil> {
  const corpo = (await resposta.json().catch(() => null)) as { detail?: unknown } | null;
  if (resposta.status === 422 && Array.isArray(corpo?.detail)) {
    const erros: ErrosDoPerfil = {};
    for (const item of corpo.detail as { loc?: unknown[] }[]) {
      const campo = item.loc?.find((parte): parte is keyof typeof MENSAGENS =>
        typeof parte === "string" && parte in MENSAGENS,
      );
      if (campo) erros[campo] = MENSAGENS[campo];
    }
    if (Object.keys(erros).length > 0) return erros;
  }
  return { geral: `A API respondeu com erro ${resposta.status}. Tente de novo.` };
}

function cabecalhos(token: string, comCorpo = false): HeadersInit {
  return {
    Accept: "application/json",
    Cookie: `${COOKIE_SESSAO}=${token}`,
    ...(comCorpo ? { "Content-Type": "application/json" } : {}),
  };
}

export async function lerPerfil(token: string, opcoes: Opcoes = {}): Promise<Perfil | null> {
  const buscar = opcoes.fetch ?? fetch;
  let resposta: Response;
  try {
    resposta = await buscar(`${opcoes.baseUrl ?? urlDaApi()}/perfil`, {
      cache: "no-store",
      headers: cabecalhos(token),
    });
  } catch {
    throw new ErroApi(SEM_CONEXAO);
  }
  if (resposta.status === 401) return null;
  if (!resposta.ok) {
    throw new ErroApi(`A API respondeu com erro ${resposta.status}.`, resposta.status);
  }
  return (await resposta.json()) as Perfil;
}

export async function salvarPerfil(
  token: string,
  dados: DadosDoPerfil,
  opcoes: Opcoes = {},
): Promise<ResultadoSalvar> {
  const buscar = opcoes.fetch ?? fetch;
  let resposta: Response;
  try {
    resposta = await buscar(`${opcoes.baseUrl ?? urlDaApi()}/perfil`, {
      method: "PUT",
      cache: "no-store",
      headers: cabecalhos(token, true),
      body: JSON.stringify(dados),
    });
  } catch {
    return { ok: false, erros: { geral: SEM_CONEXAO } };
  }
  if (resposta.status === 401) {
    return { ok: false, sessaoExpirada: true, erros: { geral: "Sua sessão expirou." } };
  }
  if (!resposta.ok) return { ok: false, erros: await errosDoPerfil(resposta) };
  return { ok: true, perfil: (await resposta.json()) as Perfil };
}
