import { ErroApi, urlDaApi } from "@/lib/api";
import type { Estatisticas, PontoDoGrafico, TotalPorDia, TotalPorGrupo } from "@/types/estatisticas";

type Opcoes = {
  baseUrl?: string;
  fetch?: typeof fetch;
};

const ROTULOS_DE_FONTE: Record<string, string> = {
  greenhouse: "Greenhouse",
  github: "GitHub",
};

const ROTULOS_DE_TIPO: Record<string, string> = {
  estagio: "Estágio",
  junior: "Júnior",
  edital: "Edital",
};

export async function buscarEstatisticas(opcoes: Opcoes = {}): Promise<Estatisticas> {
  const buscar = opcoes.fetch ?? fetch;
  let resposta: Response;
  try {
    resposta = await buscar(`${opcoes.baseUrl ?? urlDaApi()}/stats`, {
      cache: "no-store",
      headers: { Accept: "application/json" },
    });
  } catch {
    throw new ErroApi("Não foi possível falar com a API. Ela está no ar?");
  }
  if (!resposta.ok) {
    throw new ErroApi(`A API respondeu com erro ${resposta.status}.`, resposta.status);
  }
  return (await resposta.json()) as Estatisticas;
}

export function serieDiaria(dias: TotalPorDia[]): PontoDoGrafico[] {
  return dias.map(({ dia, total }) => {
    const [, mes, diaDoMes] = dia.split("-");
    return { rotulo: `${diaDoMes}/${mes}`, total };
  });
}

export function rotuloDaFonte(fonte: string): string {
  return ROTULOS_DE_FONTE[fonte] ?? fonte;
}

export function rotuloDoTipoNoPainel(tipo: string): string {
  return ROTULOS_DE_TIPO[tipo] ?? tipo;
}

export function grupos(
  itens: TotalPorGrupo[],
  rotular: (nome: string) => string = (nome) => nome,
): PontoDoGrafico[] {
  return itens
    .filter(({ total }) => total > 0)
    .map(({ nome, total }) => ({ rotulo: rotular(nome), total }))
    .sort((a, b) => b.total - a.total || a.rotulo.localeCompare(b.rotulo, "pt-BR"));
}

export function totalDosUltimosDias(dias: TotalPorDia[], quantos: number): number {
  return dias.slice(-quantos).reduce((soma, { total }) => soma + total, 0);
}

export function percentual(parte: number, todo: number): string {
  if (todo <= 0) return "0%";
  return `${Math.round((parte / todo) * 100)}%`;
}
