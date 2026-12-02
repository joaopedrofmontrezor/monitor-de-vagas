"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { TabelaDoGrafico } from "@/components/TabelaDoGrafico";
import type { PontoDoGrafico } from "@/types/estatisticas";

type Props = {
  pontos: PontoDoGrafico[];
};

const TITULO = "Vagas por área";
const ALTURA_POR_BARRA = 44;

export function GraficoVagasPorArea({ pontos }: Props) {
  const altura = Math.max(pontos.length * ALTURA_POR_BARRA + 40, 120);
  return (
    <figure className="rounded-lg border border-slate-200 bg-white p-4">
      <figcaption className="mb-3 font-semibold">{TITULO}</figcaption>
      <div aria-hidden="true" style={{ height: altura }}>
        <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 600, height: altura }}>
          <BarChart data={pontos} layout="vertical" margin={{ top: 0, right: 16, bottom: 0, left: 0 }}>
            <CartesianGrid stroke="#e2e8f0" horizontal={false} />
            <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12 }} />
            <YAxis type="category" dataKey="rotulo" width={120} tick={{ fontSize: 12 }} />
            <Tooltip formatter={(valor) => [valor, "Vagas"]} />
            <Bar dataKey="total" fill="#047857" radius={[0, 4, 4, 0]} isAnimationActive={false} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <TabelaDoGrafico titulo={TITULO} coluna="Área" pontos={pontos} />
    </figure>
  );
}
