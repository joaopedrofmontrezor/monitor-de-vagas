import type { Metadata } from "next";
import { cookies } from "next/headers";
import Link from "next/link";
import type { ReactNode } from "react";

import { COOKIE_SESSAO } from "@/lib/sessao";

import "./globals.css";

export const metadata: Metadata = {
  title: "Monitor de Vagas",
  description: "Vagas de estágio coletadas de fontes públicas, sem duplicatas.",
};

export default async function RootLayout({ children }: { children: ReactNode }) {
  const logado = (await cookies()).has(COOKIE_SESSAO);

  return (
    <html lang="pt-BR">
      <body className="min-h-screen bg-slate-50 text-slate-900 antialiased">
        <header className="border-b border-slate-200 bg-white">
          <div className="mx-auto flex max-w-4xl items-center justify-between px-4 py-3">
            <Link href="/" className="font-semibold text-emerald-800">
              Monitor de Vagas
            </Link>
            <nav className="flex gap-4 text-sm">
              <Link href="/vagas" className="text-slate-700 hover:underline">
                Vagas
              </Link>
              <Link href="/painel" className="text-slate-700 hover:underline">
                Painel
              </Link>
              {logado ? (
                <Link href="/perfil" className="text-slate-700 hover:underline">
                  Perfil
                </Link>
              ) : (
                <Link href="/login" className="font-medium text-emerald-700 hover:underline">
                  Entrar
                </Link>
              )}
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-4xl px-4 py-6">{children}</main>
      </body>
    </html>
  );
}
