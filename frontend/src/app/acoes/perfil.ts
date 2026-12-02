"use server";

import { revalidatePath } from "next/cache";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import { dadosDoFormulario, paraDados, salvarPerfil, validarPerfil } from "@/lib/perfil";
import { COOKIE_SESSAO, urlDeLogin } from "@/lib/sessao";
import { desconectarTelegram, gerarCodigoTelegram } from "@/lib/telegram";
import type { EstadoDoCodigo, EstadoDoPerfil } from "@/types/perfil";

async function tokenOuLogin(): Promise<string> {
  const token = (await cookies()).get(COOKIE_SESSAO)?.value;
  if (!token) redirect(urlDeLogin("/perfil"));
  return token;
}

export async function acaoSalvarPerfil(
  _anterior: EstadoDoPerfil,
  formulario: FormData,
): Promise<EstadoDoPerfil> {
  const token = await tokenOuLogin();
  const dados = dadosDoFormulario(formulario);
  const erros = validarPerfil(dados);
  if (Object.keys(erros).length > 0) return { dados, erros, salvo: false };

  const resultado = await salvarPerfil(token, dados);
  if (!resultado.ok) {
    if (resultado.sessaoExpirada) redirect(urlDeLogin("/perfil"));
    return { dados, erros: resultado.erros, salvo: false };
  }
  return { dados: paraDados(resultado.perfil), erros: {}, salvo: true };
}

export async function acaoGerarCodigo(): Promise<EstadoDoCodigo> {
  const token = await tokenOuLogin();
  const resultado = await gerarCodigoTelegram(token);
  if (!resultado.ok) {
    if (resultado.sessaoExpirada) redirect(urlDeLogin("/perfil"));
    return { codigo: null, erro: resultado.erro };
  }
  return { codigo: resultado.codigo };
}

export async function acaoDesconectarTelegram(): Promise<void> {
  const token = await tokenOuLogin();
  await desconectarTelegram(token);
  revalidatePath("/perfil");
}
