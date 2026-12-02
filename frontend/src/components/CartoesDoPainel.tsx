type Cartao = {
  rotulo: string;
  valor: number;
  detalhe?: string;
};

type Props = {
  cartoes: Cartao[];
};

export function CartoesDoPainel({ cartoes }: Props) {
  return (
    <dl className="grid grid-cols-1 gap-3 sm:grid-cols-3">
      {cartoes.map(({ rotulo, valor, detalhe }) => (
        <div key={rotulo} className="rounded-lg border border-slate-200 bg-white p-4">
          <dt className="text-sm text-slate-600">{rotulo}</dt>
          <dd className="mt-1 text-3xl font-bold text-emerald-800">{valor.toLocaleString("pt-BR")}</dd>
          {detalhe && <dd className="mt-1 text-xs text-slate-500">{detalhe}</dd>}
        </div>
      ))}
    </dl>
  );
}
