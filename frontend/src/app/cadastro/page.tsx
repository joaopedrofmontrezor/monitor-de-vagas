import type { Metadata } from "next";

import { acaoCadastrar } from "@/app/acoes/auth";
import { FormularioCadastro } from "@/components/FormularioCadastro";

export const metadata: Metadata = {
  title: "Criar conta | Monitor de Vagas",
};

export default function PaginaCadastro() {
  return (
    <section className="mx-auto max-w-sm space-y-5">
      <h1 className="text-2xl font-bold">Criar conta</h1>
      <p className="text-sm text-slate-600">
        Com a conta você monta seu perfil de busca e recebe as vagas novas no Telegram e por
        e-mail.
      </p>
      <FormularioCadastro acao={acaoCadastrar} />
    </section>
  );
}
