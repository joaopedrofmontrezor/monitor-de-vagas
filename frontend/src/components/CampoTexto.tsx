type Props = {
  nome: string;
  rotulo: string;
  tipo?: "text" | "email" | "password";
  erro?: string;
  valorInicial?: string;
  autoComplete?: string;
  minimo?: number;
  maximo?: number;
};

export function CampoTexto({
  nome,
  rotulo,
  tipo = "text",
  erro,
  valorInicial,
  autoComplete,
  minimo,
  maximo,
}: Props) {
  const idErro = `${nome}-erro`;
  return (
    <div className="flex flex-col gap-1 text-sm">
      <label htmlFor={nome} className="font-medium text-slate-700">
        {rotulo}
      </label>
      <input
        id={nome}
        name={nome}
        type={tipo}
        required
        defaultValue={valorInicial}
        autoComplete={autoComplete}
        minLength={minimo}
        maxLength={maximo}
        aria-invalid={erro ? true : undefined}
        aria-describedby={erro ? idErro : undefined}
        className="rounded-md border border-slate-300 px-3 py-2 aria-invalid:border-red-500"
      />
      {erro && (
        <span id={idErro} className="text-red-700">
          {erro}
        </span>
      )}
    </div>
  );
}
