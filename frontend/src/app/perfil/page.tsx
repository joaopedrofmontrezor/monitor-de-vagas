import type { Metadata } from "next";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import { acaoSair } from "@/app/acoes/auth";
import { acaoDesconectarTelegram, acaoGerarCodigo, acaoSalvarPerfil } from "@/app/acoes/perfil";
import { BlocoTelegram } from "@/components/BlocoTelegram";
import { FormularioPerfil } from "@/components/FormularioPerfil";
import { usuarioAtual } from "@/lib/auth";
import { lerPerfil, paraDados } from "@/lib/perfil";
import { COOKIE_SESSAO, urlDeLogin } from "@/lib/sessao";

export const metadata: Metadata = {
  title: "Perfil | Monitor de Vagas",
};

export default async function PaginaPerfil() {
  const token = (await cookies()).get(COOKIE_SESSAO)?.value;
  const usuario = token ? await usuarioAtual(token) : null;
  const perfil = token && usuario ? await lerPerfil(token) : null;
  if (!usuario || !perfil) redirect(urlDeLogin("/perfil"));

  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Seu perfil</h1>
          <p className="text-sm text-slate-600">
            Você entrou como <strong>{usuario.email}</strong>.
          </p>
        </div>
        <form action={acaoSair}>
          <button
            type="submit"
            className="rounded-md border border-slate-300 px-4 py-2 text-sm font-medium hover:bg-slate-50"
          >
            Sair
          </button>
        </form>
      </div>
      <FormularioPerfil acao={acaoSalvarPerfil} inicial={paraDados(perfil)} configurado={perfil.configurado} />
      <BlocoTelegram
        vinculado={usuario.telegram_vinculado}
        acaoGerar={acaoGerarCodigo}
        acaoDesconectar={acaoDesconectarTelegram}
      />
    </section>
  );
}
