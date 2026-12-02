export type TotalPorDia = {
  dia: string;
  total: number;
};

export type TotalPorGrupo = {
  nome: string;
  total: number;
};

export type Estatisticas = {
  total_vagas: number;
  total_alertas: number;
  total_usuarios: number;
  ultima_coleta: string | null;
  vagas_por_dia: TotalPorDia[];
  vagas_por_fonte: TotalPorGrupo[];
  vagas_por_tipo: TotalPorGrupo[];
  vagas_por_area: TotalPorGrupo[];
};

export type PontoDoGrafico = {
  rotulo: string;
  total: number;
};
