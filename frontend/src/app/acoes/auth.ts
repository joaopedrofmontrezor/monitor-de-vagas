"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import { cadastrar, entrar, sair, temErros, validarCadastro } from "@/lib/auth";
import { COOKIE_SESSAO, destinoSeguro } from "@/lib/sessao";
import type { EstadoDoFormulario } from "@/types/usuario";

function texto(dados: FormData, campo: string): string {
  const valor = dados.get(campo);
  return typeof valor === "string" ? valor : "";
}

export async function acaoCadastrar(
  _anterior: EstadoDoFormulario,
  dados: FormData,
): Promise<EstadoDoFormulario> {
  const email = texto(dados, "email").trim();
  const senha = texto(dados, "senha");
  const erros = validarCadastro({ email, senha, confirmacao: texto(dados, "confirmacao") });
  if (temErros(erros)) return { erros, email };

  const resultado = await cadastrar(email, senha);
  if (!resultado.ok) return { erros: resultado.erros, email };
  redirect("/login?cadastro=ok");
}

export async function acaoEntrar(
  _anterior: EstadoDoFormulario,
  dados: FormData,
): Promise<EstadoDoFormulario> {
  const email = texto(dados, "email").trim();
  const senha = texto(dados, "senha");
  if (!email || !senha) return { erros: { geral: "Preencha e-mail e senha." }, email };

  const resultado = await entrar(email, senha);
  if (!resultado.ok) return { erros: resultado.erros, email };

  const loja = await cookies();
  loja.set(COOKIE_SESSAO, resultado.sessao.valor, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: resultado.sessao.maxAge,
  });
  redirect(destinoSeguro(dados.get("proximo")));
}

export async function acaoSair(): Promise<void> {
  const loja = await cookies();
  const token = loja.get(COOKIE_SESSAO)?.value;
  if (token) await sair(token);
  loja.delete(COOKIE_SESSAO);
  redirect("/vagas");
}
