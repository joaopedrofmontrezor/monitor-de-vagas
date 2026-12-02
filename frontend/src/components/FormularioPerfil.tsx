"use client";

import { useActionState } from "react";

import { CampoPalavrasChave } from "@/components/CampoPalavrasChave";
import { TAMANHO_MAXIMO_CIDADE } from "@/lib/perfil";
import type { DadosDoPerfil, EstadoDoPerfil } from "@/types/perfil";

type Props = {
  acao: (anterior: EstadoDoPerfil, dados: FormData) => Promise<EstadoDoPerfil>;
  inicial: DadosDoPerfil;
  configurado: boolean;
};

export function FormularioPerfil({ acao, inicial, configurado }: Props) {
  const [estado, enviar, enviando] = useActionState(acao, { dados: inicial, erros: {}, salvo: false });
  const { dados, erros } = estado;
  const versao = `${dados.palavras_chave.join("|")}#${dados.cidade ?? ""}#${dados.tipo}`;

  return (
    <form action={enviar} noValidate className="space-y-4 rounded-lg border border-slate-200 bg-white p-6">
      <div>
        <h2 className="text-lg font-semibold">O que você procura</h2>
        {!configurado && !estado.salvo && (
          <p className="text-sm text-slate-600">
            Preencha e salve para começar a receber alertas das vagas novas.
          </p>
        )}
      </div>
      {estado.salvo && (
        <p role="status" className="rounded-md bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
          Perfil salvo. As próximas vagas que combinarem com ele viram alerta.
        </p>
      )}
      {erros.geral && (
        <p role="alert" className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-800">
          {erros.geral}
        </p>
      )}
      {dados.area && <input type="hidden" name="area" value={dados.area} />}

      <CampoPalavrasChave key={`palavras${versao}`} iniciais={dados.palavras_chave} erro={erros.palavras_chave} />

      <div className="flex flex-col gap-1 text-sm">
        <label htmlFor="cidade" className="font-medium text-slate-700">
          Cidade
        </label>
        <input
          key={`cidade${versao}`}
          id="cidade"
          name="cidade"
          type="text"
          defaultValue={dados.cidade ?? ""}
          maxLength={TAMANHO_MAXIMO_CIDADE + 10}
          placeholder="Ex.: São Paulo, Campinas"
          aria-invalid={erros.cidade ? true : undefined}
          aria-describedby={`cidade-ajuda${erros.cidade ? " cidade-erro" : ""}`}
          className="rounded-md border border-slate-300 px-3 py-2 aria-invalid:border-red-500"
        />
        <span id="cidade-ajuda" className="text-slate-500">
          Vazio = vagas presenciais de qualquer cidade.
        </span>
        {erros.cidade && (
          <span id="cidade-erro" className="text-red-700">
            {erros.cidade}
          </span>
        )}
      </div>

      <div className="flex flex-col gap-1 text-sm">
        <label htmlFor="tipo" className="font-medium text-slate-700">
          Nível
        </label>
        <select
          key={`tipo${versao}`}
          id="tipo"
          name="tipo"
          defaultValue={dados.tipo}
          aria-invalid={erros.tipo ? true : undefined}
          aria-describedby={erros.tipo ? "tipo-erro" : undefined}
          className="rounded-md border border-slate-300 bg-white px-3 py-2 aria-invalid:border-red-500"
        >
          <option value="estagio">Estágio</option>
          <option value="junior">Júnior</option>
        </select>
        {erros.tipo && (
          <span id="tipo-erro" className="text-red-700">
            {erros.tipo}
          </span>
        )}
      </div>

      <label className="flex items-center gap-2 text-sm">
        <input key={`remoto${versao}`} type="checkbox" name="aceita_remoto" defaultChecked={dados.aceita_remoto} />
        Aceito vagas remotas
      </label>
      <label className="flex items-center gap-2 text-sm">
        <input key={`ativo${versao}`} type="checkbox" name="ativo" defaultChecked={dados.ativo} />
        Receber alertas (desmarque para pausar Telegram e e-mail)
      </label>

      <button
        type="submit"
        disabled={enviando}
        className="rounded-md bg-emerald-700 px-4 py-2 font-medium text-white hover:bg-emerald-800 disabled:opacity-60"
      >
        {enviando ? "Salvando..." : "Salvar perfil"}
      </button>
    </form>
  );
}
