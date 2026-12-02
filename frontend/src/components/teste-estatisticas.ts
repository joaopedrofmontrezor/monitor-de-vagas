import type { Estatisticas, TotalPorDia } from "@/types/estatisticas";

export function diasComZeros(ultimos: number[] = []): TotalPorDia[] {
  const inicio = Date.UTC(2026, 10, 9);
  return Array.from({ length: 30 }, (_, i) => ({
    dia: new Date(inicio + i * 86_400_000).toISOString().slice(0, 10),
    total: ultimos[i - (30 - ultimos.length)] ?? 0,
  }));
}

export function criarEstatisticas(campos: Partial<Estatisticas> = {}): Estatisticas {
  return {
    total_vagas: 60,
    total_alertas: 3,
    total_usuarios: 2,
    ultima_coleta: "2026-12-08T17:30:00Z",
    vagas_por_dia: diasComZeros([28, 0, 0, 0, 0, 0, 32]),
    vagas_por_fonte: [
      { nome: "greenhouse", total: 58 },
      { nome: "github", total: 2 },
    ],
    vagas_por_tipo: [
      { nome: "junior", total: 34 },
      { nome: "estagio", total: 26 },
    ],
    vagas_por_area: [
      { nome: "Desenvolvimento", total: 30 },
      { nome: "Dados", total: 18 },
      { nome: "Outras", total: 12 },
    ],
    ...campos,
  };
}
