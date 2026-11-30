import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { FormularioCadastro } from "@/components/FormularioCadastro";

describe("FormularioCadastro", () => {
  it("mostra cada erro no campo certo", async () => {
    const acao = vi.fn(async () => ({
      erros: { email: "E-mail já cadastrado", confirmacao: "As senhas não são iguais." },
      email: "ana@exemplo.com",
    }));
    render(<FormularioCadastro acao={acao} />);

    await userEvent.type(screen.getByLabelText("E-mail"), "ana@exemplo.com");
    await userEvent.type(screen.getByLabelText(/^Senha/), "12345678");
    await userEvent.type(screen.getByLabelText("Repita a senha"), "87654321");
    await userEvent.click(screen.getByRole("button", { name: "Criar conta" }));

    const email = await screen.findByLabelText("E-mail");
    expect(await screen.findByText("E-mail já cadastrado")).toBeInTheDocument();
    expect(email).toHaveAttribute("aria-invalid", "true");
    expect(email).toHaveAccessibleDescription("E-mail já cadastrado");
    expect(screen.getByLabelText("Repita a senha")).toHaveAccessibleDescription(
      "As senhas não são iguais.",
    );
    expect(screen.getByLabelText(/^Senha/)).not.toHaveAttribute("aria-invalid");
  });

  it("começa sem erros e com link para entrar", () => {
    render(<FormularioCadastro acao={vi.fn()} />);

    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Entrar" })).toHaveAttribute("href", "/login");
  });
});
