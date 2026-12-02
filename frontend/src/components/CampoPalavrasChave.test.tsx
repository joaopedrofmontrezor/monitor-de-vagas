import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { CampoPalavrasChave } from "@/components/CampoPalavrasChave";

function chips() {
  return Array.from(document.querySelectorAll<HTMLInputElement>('input[name="palavras_chave"]')).map(
    (input) => input.value,
  );
}

const campo = () => screen.getByLabelText("Palavras-chave");

describe("CampoPalavrasChave", () => {
  it("Enter e vírgula viram chips, com input escondido para o formulário", async () => {
    render(<CampoPalavrasChave iniciais={["python"]} />);

    await userEvent.type(campo(), "react{Enter}ciência de dados,");

    expect(chips()).toEqual(["python", "react", "ciência de dados"]);
    expect(campo()).toHaveValue("");
  });

  it("não repete palavra, nem com acento ou maiúscula diferente", async () => {
    render(<CampoPalavrasChave iniciais={["Estágio"]} />);

    await userEvent.type(campo(), "estagio{Enter}");

    expect(chips()).toEqual(["Estágio"]);
    expect(screen.getByText('"estagio" já está na lista.')).toBeInTheDocument();
  });

  it("o × e o Backspace removem", async () => {
    render(<CampoPalavrasChave iniciais={["python", "dados", "sql"]} />);

    await userEvent.click(screen.getByRole("button", { name: "Remover dados" }));
    expect(chips()).toEqual(["python", "sql"]);

    await userEvent.type(campo(), "{Backspace}");
    expect(chips()).toEqual(["python"]);
  });

  it("palavra longa demais não entra", async () => {
    render(<CampoPalavrasChave iniciais={[]} />);

    await userEvent.type(campo(), `${"x".repeat(41)}{Enter}`);

    expect(chips()).toEqual([]);
    expect(screen.getByText("Cada palavra-chave pode ter até 40 caracteres.")).toBeInTheDocument();
  });

  it("com 10 palavras o campo trava", () => {
    render(<CampoPalavrasChave iniciais={Array.from({ length: 10 }, (_, i) => `p${i}`)} />);

    expect(campo()).toBeDisabled();
  });

  it("texto pendente vira chip ao sair do campo", async () => {
    render(<CampoPalavrasChave iniciais={[]} />);

    await userEvent.type(campo(), "node.js");
    await userEvent.tab();

    expect(chips()).toEqual(["node.js"]);
  });

  it("mostra o erro vindo do servidor", () => {
    render(<CampoPalavrasChave iniciais={[]} erro="Use até 10 palavras-chave de até 40 caracteres." />);

    expect(campo()).toHaveAttribute("aria-invalid", "true");
    expect(campo()).toHaveAccessibleDescription(/Use até 10 palavras-chave/);
  });
});
