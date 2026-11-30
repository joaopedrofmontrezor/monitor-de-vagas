"use client";

import Link from "next/link";
import { useActionState } from "react";

import { CampoTexto } from "@/components/CampoTexto";
import { TAMANHO_MAXIMO_SENHA, TAMANHO_MINIMO_SENHA } from "@/lib/auth";
import type { EstadoDoFormulario } from "@/types/usuario";

type Props = {
  acao: (anterior: EstadoDoFormulario, dados: FormData) => Promise<EstadoDoFormulario>;
};

const INICIAL: EstadoDoFormulario = { erros: {}, email: "" };

export function FormularioCadastro({ acao }: Props) {
  const [estado, enviar, enviando] = useActionState(acao, INICIAL);

  return (
    <form action={enviar} noValidate className="space-y-4 rounded-lg border border-slate-200 bg-white p-6">
      {estado.erros.geral && (
        <p role="alert" className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-800">
          {estado.erros.geral}
        </p>
      )}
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
        rotulo={`Senha (mínimo de ${TAMANHO_MINIMO_SENHA} caracteres)`}
        tipo="password"
        autoComplete="new-password"
        minimo={TAMANHO_MINIMO_SENHA}
        maximo={TAMANHO_MAXIMO_SENHA}
        erro={estado.erros.senha}
      />
      <CampoTexto
        nome="confirmacao"
        rotulo="Repita a senha"
        tipo="password"
        autoComplete="new-password"
        erro={estado.erros.confirmacao}
      />
      <button
        type="submit"
        disabled={enviando}
        className="w-full rounded-md bg-emerald-700 px-4 py-2 font-medium text-white hover:bg-emerald-800 disabled:opacity-60"
      >
        {enviando ? "Criando conta..." : "Criar conta"}
      </button>
      <p className="text-center text-sm text-slate-600">
        Já tem conta?{" "}
        <Link href="/login" className="text-emerald-700 hover:underline">
          Entrar
        </Link>
      </p>
    </form>
  );
}
