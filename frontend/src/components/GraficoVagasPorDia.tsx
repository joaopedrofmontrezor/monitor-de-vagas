"use client";

import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { TabelaDoGrafico } from "@/components/TabelaDoGrafico";
import type { PontoDoGrafico } from "@/types/estatisticas";

type Props = {
  pontos: PontoDoGrafico[];
};

const TITULO = "Vagas novas por dia (últimos 30 dias)";

export function GraficoVagasPorDia({ pontos }: Props) {
  return (
    <figure className="rounded-lg border border-slate-200 bg-white p-4">
      <figcaption className="mb-3 font-semibold">{TITULO}</figcaption>
      <div aria-hidden="true" className="h-64">
        <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 600, height: 256 }}>
          <LineChart data={pontos} margin={{ top: 8, right: 12, bottom: 0, left: -20 }}>
            <CartesianGrid stroke="#e2e8f0" vertical={false} />
            <XAxis dataKey="rotulo" tick={{ fontSize: 12 }} interval="preserveStartEnd" minTickGap={24} />
            <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
            <Tooltip formatter={(valor) => [valor, "Vagas"]} labelFormatter={(rotulo) => `Dia ${rotulo}`} />
            <Line type="linear" dataKey="total" stroke="#047857" strokeWidth={2} dot={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <TabelaDoGrafico titulo={TITULO} coluna="Dia" pontos={pontos} />
    </figure>
  );
}
