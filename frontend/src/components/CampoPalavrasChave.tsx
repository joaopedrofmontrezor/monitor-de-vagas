"use client";

import { useState, type KeyboardEvent } from "react";

import { MAX_PALAVRAS, TAMANHO_MAXIMO_PALAVRA, jaTem, limparPalavra } from "@/lib/perfil";

type Props = {
  iniciais: string[];
  erro?: string;
};

const ID = "palavras_chave";

export function CampoPalavrasChave({ iniciais, erro }: Props) {
  const [palavras, setPalavras] = useState(iniciais);
  const [texto, setTexto] = useState("");
  const [aviso, setAviso] = useState<string | null>(null);
  const cheio = palavras.length >= MAX_PALAVRAS;
  const mensagem = aviso ?? erro;

  function adicionar(bruto: string) {
    const palavra = limparPalavra(bruto.replace(/,/g, " "));
    if (!palavra) return;
    if (palavra.length > TAMANHO_MAXIMO_PALAVRA) {
      setAviso(`Cada palavra-chave pode ter até ${TAMANHO_MAXIMO_PALAVRA} caracteres.`);
      return;
    }
    if (jaTem(palavras, palavra)) {
      setAviso(`"${palavra}" já está na lista.`);
      setTexto("");
      return;
    }
    if (cheio) {
      setAviso(`Use no máximo ${MAX_PALAVRAS} palavras-chave.`);
      return;
    }
    setPalavras([...palavras, palavra]);
    setTexto("");
    setAviso(null);
  }

  function remover(indice: number) {
    setPalavras(palavras.filter((_, i) => i !== indice));
    setAviso(null);
  }

  function teclou(evento: KeyboardEvent<HTMLInputElement>) {
    if (evento.key === "Enter" || evento.key === ",") {
      evento.preventDefault();
      adicionar(texto);
    } else if (evento.key === "Backspace" && texto === "" && palavras.length > 0) {
      remover(palavras.length - 1);
    }
  }

  return (
    <div className="flex flex-col gap-1 text-sm">
      <label htmlFor={ID} className="font-medium text-slate-700">
        Palavras-chave
      </label>
      <div
        className={`flex flex-wrap gap-2 rounded-md border px-2 py-2 ${mensagem ? "border-red-500" : "border-slate-300"}`}
      >
        <ul aria-label="Palavras escolhidas" className="contents">
          {palavras.map((palavra, indice) => (
            <li
              key={palavra}
              className="flex items-center gap-1 rounded-full bg-emerald-50 py-1 pr-1 pl-3 text-emerald-900"
            >
              {palavra}
              <button
                type="button"
                onClick={() => remover(indice)}
                aria-label={`Remover ${palavra}`}
                className="rounded-full px-1.5 text-emerald-700 hover:bg-emerald-100"
              >
                ×
              </button>
              <input type="hidden" name="palavras_chave" value={palavra} />
            </li>
          ))}
        </ul>
        <input
          id={ID}
          type="text"
          value={texto}
          onChange={(evento) => setTexto(evento.target.value)}
          onKeyDown={teclou}
          onBlur={() => adicionar(texto)}
          disabled={cheio}
          maxLength={TAMANHO_MAXIMO_PALAVRA + 10}
          placeholder={cheio ? "Limite de 10 atingido" : "Digite e aperte Enter"}
          aria-invalid={mensagem ? true : undefined}
          aria-describedby={`${ID}-ajuda${mensagem ? ` ${ID}-erro` : ""}`}
          className="min-w-40 flex-1 px-1 py-1 outline-none disabled:bg-transparent"
        />
      </div>
      <span id={`${ID}-ajuda`} className="text-slate-500">
        Até {MAX_PALAVRAS}. A vaga precisa ter pelo menos uma delas no título ou na descrição
        (palavra inteira: &quot;java&quot; não pega &quot;javascript&quot;). Sem nenhuma, você não
        recebe alertas.
      </span>
      {mensagem && (
        <span id={`${ID}-erro`} className="text-red-700">
          {mensagem}
        </span>
      )}
    </div>
  );
}
