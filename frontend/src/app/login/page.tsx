import type { Metadata } from "next";

import { acaoEntrar } from "@/app/acoes/auth";
import { FormularioLogin } from "@/components/FormularioLogin";
import { destinoSeguro } from "@/lib/sessao";
import type { ParametrosDaUrl } from "@/types/vaga";

export const metadata: Metadata = {
  title: "Entrar | Monitor de Vagas",
};

type Props = {
  searchParams: Promise<ParametrosDaUrl>;
};

export default async function PaginaLogin({ searchParams }: Props) {
  const parametros = await searchParams;
  const proximo = typeof parametros.proximo === "string" ? destinoSeguro(parametros.proximo) : undefined;
  const aviso =
    parametros.cadastro === "ok" ? "Conta criada! Agora entre com seu e-mail e senha." : undefined;

  return (
    <section className="mx-auto max-w-sm space-y-5">
      <h1 className="text-2xl font-bold">Entrar</h1>
      <FormularioLogin acao={acaoEntrar} proximo={proximo} aviso={aviso} />
    </section>
  );
}
