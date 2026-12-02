"use client";

import { useRouter } from "next/navigation";
import { useActionState } from "react";

import { horaDeExpirar } from "@/lib/telegram";
import type { EstadoDoCodigo } from "@/types/perfil";

type Props = {
  vinculado: boolean;
  acaoGerar: () => Promise<EstadoDoCodigo>;
  acaoDesconectar: () => Promise<void>;
};

const BOTAO =
  "rounded-md border border-slate-300 px-4 py-2 text-sm font-medium hover:bg-slate-50 disabled:opacity-60";

export function BlocoTelegram({ vinculado, acaoGerar, acaoDesconectar }: Props) {
  const router = useRouter();
  const [estado, gerar, gerando] = useActionState(() => acaoGerar(), { codigo: null });
  const { codigo, erro } = estado;

  return (
    <section aria-labelledby="titulo-telegram" className="space-y-3 rounded-lg border border-slate-200 bg-white p-6">
      <h2 id="titulo-telegram" className="text-lg font-semibold">
        Conectar Telegram
      </h2>
      {vinculado ? (
        <>
          <p className="text-sm text-emerald-800">
            Telegram conectado. As vagas que combinarem com o seu perfil chegam lá.
          </p>
          <form action={acaoDesconectar}>
            <button type="submit" className={BOTAO}>
              Desconectar
            </button>
          </form>
        </>
      ) : (
        <>
          <p className="text-sm text-slate-600">
            Receba cada vaga nova no Telegram, na hora. Gere um código e mande para o bot.
          </p>
          {erro && (
            <p role="alert" className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-800">
              {erro}
            </p>
          )}
          {codigo && (
            <div className="space-y-2 rounded-md bg-slate-50 p-4 text-sm">
              <p>
                Seu código: <strong className="font-mono text-2xl tracking-widest">{codigo.codigo}</strong>
              </p>
              <p className="text-slate-600">Vale até {horaDeExpirar(codigo.expira_em)} (10 minutos).</p>
              {codigo.link ? (
                <p>
                  <a
                    href={codigo.link}
                    target="_blank"
                    rel="noreferrer"
                    className="font-medium text-emerald-700 hover:underline"
                  >
                    Abrir @{codigo.bot} no Telegram
                  </a>{" "}
                  e tocar em &quot;Começar&quot;, ou mandar <code>/start {codigo.codigo}</code>.
                </p>
              ) : (
                <p>
                  Mande <code>/start {codigo.codigo}</code> para o bot do Monitor de Vagas.
                </p>
              )}
              <button type="button" onClick={() => router.refresh()} className={BOTAO}>
                Já mandei, atualizar
              </button>
            </div>
          )}
          <form action={gerar}>
            <button type="submit" disabled={gerando} className={BOTAO}>
              {gerando ? "Gerando..." : codigo ? "Gerar outro código" : "Gerar código"}
            </button>
          </form>
        </>
      )}
    </section>
  );
}
