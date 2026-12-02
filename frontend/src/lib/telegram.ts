import { urlDaApi } from "@/lib/api";
import { COOKIE_SESSAO } from "@/lib/sessao";
import type { CodigoTelegram } from "@/types/perfil";

type Opcoes = {
  baseUrl?: string;
  fetch?: typeof fetch;
};

export type ResultadoCodigo =
  | { ok: true; codigo: CodigoTelegram }
  | { ok: false; sessaoExpirada?: boolean; erro: string };

const SEM_CONEXAO = "Não foi possível falar com a API. Ela está no ar?";

const FORMATO_HORA = new Intl.DateTimeFormat("pt-BR", {
  hour: "2-digit",
  minute: "2-digit",
  timeZone: "America/Sao_Paulo",
});

export function horaDeExpirar(iso: string): string {
  return FORMATO_HORA.format(new Date(iso));
}

export async function gerarCodigoTelegram(
  token: string,
  opcoes: Opcoes = {},
): Promise<ResultadoCodigo> {
  const buscar = opcoes.fetch ?? fetch;
  let resposta: Response;
  try {
    resposta = await buscar(`${opcoes.baseUrl ?? urlDaApi()}/telegram/codigo`, {
      method: "POST",
      cache: "no-store",
      headers: { Accept: "application/json", Cookie: `${COOKIE_SESSAO}=${token}` },
    });
  } catch {
    return { ok: false, erro: SEM_CONEXAO };
  }
  if (resposta.status === 401) return { ok: false, sessaoExpirada: true, erro: "Sua sessão expirou." };
  if (!resposta.ok) {
    const corpo = (await resposta.json().catch(() => null)) as { detail?: unknown } | null;
    const detalhe = typeof corpo?.detail === "string" ? corpo.detail : null;
    return { ok: false, erro: detalhe ?? `A API respondeu com erro ${resposta.status}.` };
  }
  return { ok: true, codigo: (await resposta.json()) as CodigoTelegram };
}

export async function desconectarTelegram(token: string, opcoes: Opcoes = {}): Promise<boolean> {
  const buscar = opcoes.fetch ?? fetch;
  try {
    const resposta = await buscar(`${opcoes.baseUrl ?? urlDaApi()}/telegram`, {
      method: "DELETE",
      cache: "no-store",
      headers: { Cookie: `${COOKIE_SESSAO}=${token}` },
    });
    return resposta.ok;
  } catch {
    return false;
  }
}
