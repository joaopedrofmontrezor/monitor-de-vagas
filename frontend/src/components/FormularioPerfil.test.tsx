import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { FormularioPerfil } from "@/components/FormularioPerfil";
import type { DadosDoPerfil, EstadoDoPerfil } from "@/types/perfil";

const INICIAL: DadosDoPerfil = {
  area: null,
  palavras_chave: ["python"],
  cidade: null,
  aceita_remoto: true,
  tipo: "estagio",
  ativo: true,
};

type Acao = (anterior: EstadoDoPerfil, dados: FormData) => Promise<EstadoDoPerfil>;

function renderizar(acao: Acao, configurado = true) {
  render(<FormularioPerfil acao={acao} inicial={INICIAL} configurado={configurado} />);
}

describe("FormularioPerfil", () => {
  it("envia os campos e mostra a confirmação com o valor normalizado", async () => {
    const acao = vi.fn<Acao>(async () => ({
      dados: { ...INICIAL, palavras_chave: ["python", "dados"], cidade: "São Paulo - SP", tipo: "junior" },
      erros: {},
      salvo: true,
    }));
    renderizar(acao, false);
    expect(screen.getByText(/Preencha e salve/)).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText("Palavras-chave"), "dados{Enter}");
    await userEvent.type(screen.getByLabelText("Cidade"), "sp");
    await userEvent.selectOptions(screen.getByLabelText("Nível"), "junior");
    await userEvent.click(screen.getByLabelText("Aceito vagas remotas"));
    await userEvent.click(screen.getByRole("button", { name: "Salvar perfil" }));

    await vi.waitFor(() => expect(acao).toHaveBeenCalledTimes(1));
    const dados = acao.mock.calls[0][1];
    expect(dados.getAll("palavras_chave")).toEqual(["python", "dados"]);
    expect(dados.get("cidade")).toBe("sp");
    expect(dados.get("tipo")).toBe("junior");
    expect(dados.get("aceita_remoto")).toBeNull();
    expect(dados.get("ativo")).toBe("on");

    expect(await screen.findByRole("status")).toHaveTextContent("Perfil salvo.");
    expect(screen.getByLabelText("Cidade")).toHaveValue("São Paulo - SP");
    expect(screen.queryByText(/Preencha e salve/)).not.toBeInTheDocument();
  });

  it("erro da API aparece no campo certo", async () => {
    const acao = vi.fn<Acao>(async () => ({
      dados: { ...INICIAL, cidade: "x".repeat(130) },
      erros: { cidade: "A cidade pode ter até 120 caracteres." },
      salvo: false,
    }));
    renderizar(acao);

    await userEvent.click(screen.getByRole("button", { name: "Salvar perfil" }));

    await vi.waitFor(() =>
      expect(screen.getByLabelText("Cidade")).toHaveAttribute("aria-invalid", "true"),
    );
    expect(screen.getByLabelText("Cidade")).toHaveAccessibleDescription(
      /A cidade pode ter até 120 caracteres./,
    );
    expect(screen.getByLabelText("Palavras-chave")).not.toHaveAttribute("aria-invalid");
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  it("erro geral aparece no topo", async () => {
    const acao = vi.fn<Acao>(async () => ({
      dados: INICIAL,
      erros: { geral: "Não foi possível falar com a API. Ela está no ar?" },
      salvo: false,
    }));
    renderizar(acao);

    await userEvent.click(screen.getByRole("button", { name: "Salvar perfil" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Ela está no ar?");
  });

  it("mantém a área que veio da API", () => {
    render(<FormularioPerfil acao={vi.fn()} inicial={{ ...INICIAL, area: "Dados" }} configurado />);

    expect(document.querySelector('input[name="area"]')).toHaveValue("Dados");
  });
});
