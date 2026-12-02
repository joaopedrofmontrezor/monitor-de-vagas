import { percentual } from "@/lib/estatisticas";
import type { PontoDoGrafico } from "@/types/estatisticas";

type Props = {
  titulo: string;
  pontos: PontoDoGrafico[];
};

export function ListaDeGrupos({ titulo, pontos }: Props) {
  const total = pontos.reduce((soma, { total: n }) => soma + n, 0);
  return (
    <section className="rounded-lg border border-slate-200 bg-white p-4">
      <h2 className="mb-3 font-semibold">{titulo}</h2>
      <ul className="space-y-2 text-sm">
        {pontos.map(({ rotulo, total: n }) => (
          <li key={rotulo}>
            <div className="flex justify-between">
              <span>{rotulo}</span>
              <span className="text-slate-600">
                {n.toLocaleString("pt-BR")} ({percentual(n, total)})
              </span>
            </div>
            <div className="mt-1 h-2 rounded bg-slate-100">
              <div className="h-2 rounded bg-emerald-600" style={{ width: percentual(n, total) }} />
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
