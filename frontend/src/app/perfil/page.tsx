import type { Metadata } from "next";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import { acaoSair } from "@/app/acoes/auth";
import { usuarioAtual } from "@/lib/auth";
import { COOKIE_SESSAO, urlDeLogin } from "@/lib/sessao";

export const metadata: Metadata = {
  title: "Perfil | Monitor de Vagas",
};

export default async function PaginaPerfil() {
  const token = (await cookies()).get(COOKIE_SESSAO)?.value;
  const usuario = token ? await usuarioAtual(token) : null;
  if (!usuario) redirect(urlDeLogin("/perfil"));

  return (
    <section className="space-y-5">
      <h1 className="text-2xl font-bold">Seu perfil</h1>
      <div className="rounded-lg border border-slate-200 bg-white p-6">
        <p>
          Você entrou como <strong>{usuario.email}</strong>.
        </p>
        <p className="mt-2 text-sm text-slate-600">
          Em breve: palavras-chave, cidade e o vínculo com o Telegram para receber os alertas.
        </p>
        <form action={acaoSair} className="mt-4">
          <button
            type="submit"
            className="rounded-md border border-slate-300 px-4 py-2 text-sm font-medium hover:bg-slate-50"
          >
            Sair
          </button>
        </form>
      </div>
    </section>
  );
}
