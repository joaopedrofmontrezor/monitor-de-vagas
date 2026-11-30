"use client";

import Link from "next/link";
import { useActionState } from "react";

import { CampoTexto } from "@/components/CampoTexto";
import type { EstadoDoFormulario } from "@/types/usuario";

type Props = {
  acao: (anterior: EstadoDoFormulario, dados: FormData) => Promise<EstadoDoFormulario>;
  proximo?: string;
  aviso?: string;
};

const INICIAL: EstadoDoFormulario = { erros: {}, email: "" };

export function FormularioLogin({ acao, proximo, aviso }: Props) {
  const [estado, enviar, enviando] = useActionState(acao, INICIAL);

  return (
    <form action={enviar} noValidate className="space-y-4 rounded-lg border border-slate-200 bg-white p-6">
      {aviso && !estado.erros.geral && (
        <p role="status" className="rounded-md bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
          {aviso}
        </p>
      )}
      {estado.erros.geral && (
        <p role="alert" className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-800">
          {estado.erros.geral}
        </p>
      )}
      {proximo && <input type="hidden" name="proximo" value={proximo} />}
      <CampoTexto
        nome="email"
        rotulo="E-mail"
        tipo="email"
        autoComplete="email"
        valorInicial={estado.email}
        erro={estado.erros.email}
      />
      <CampoTexto
        nome="senha"
        rotulo="Senha"
        tipo="password"
        autoComplete="current-password"
        erro={estado.erros.senha}
      />
      <button
        type="submit"
        disabled={enviando}
        className="w-full rounded-md bg-emerald-700 px-4 py-2 font-medium text-white hover:bg-emerald-800 disabled:opacity-60"
      >
        {enviando ? "Entrando..." : "Entrar"}
      </button>
      <p className="text-center text-sm text-slate-600">
        Não tem conta?{" "}
        <Link href="/cadastro" className="text-emerald-700 hover:underline">
          Criar conta
        </Link>
      </p>
    </form>
  );
}
