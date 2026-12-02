"use client";

import { EstadoErro } from "@/components/Estados";

type Props = {
  error: Error;
  reset: () => void;
};

export default function ErroPainel({ reset }: Props) {
  return (
    <EstadoErro
      titulo="Não deu para carregar o painel."
      mensagem="Algo deu errado ao montar a página."
      tentarDeNovo={reset}
    />
  );
}
