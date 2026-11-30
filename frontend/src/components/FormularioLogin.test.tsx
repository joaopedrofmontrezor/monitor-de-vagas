import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { FormularioLogin } from "@/components/FormularioLogin";
import type { EstadoDoFormulario } from "@/types/usuario";

describe("FormularioLogin", () => {
  it("envia e-mail, senha e o destino", async () => {
    const acao = vi.fn(async (_: EstadoDoFormulario, dados: FormData) => ({
      erros: {},
      email: String(dados.get("email")),
    }));
    render(<FormularioLogin acao={acao} proximo="/perfil" />);

    await userEvent.type(screen.getByLabelText("E-mail"), "ana@exemplo.com");
    await userEvent.type(screen.getByLabelText("Senha"), "12345678");
    await userEvent.click(screen.getByRole("button", { name: "Entrar" }));

    await vi.waitFor(() => expect(acao).toHaveBeenCalledTimes(1));
    const dados = acao.mock.calls[0][1];
    expect(dados.get("email")).toBe("ana@exemplo.com");
    expect(dados.get("senha")).toBe("12345678");
    expect(dados.get("proximo")).toBe("/perfil");
  });

  it("mostra o erro geral da API e mantém o e-mail", async () => {
    const acao = vi.fn(async () => ({
      erros: { geral: "E-mail ou senha incorretos" },
      email: "ana@exemplo.com",
    }));
    render(<FormularioLogin acao={acao} aviso="Conta criada!" />);
    expect(screen.getByRole("status")).toHaveTextContent("Conta criada!");

    await userEvent.type(screen.getByLabelText("E-mail"), "ana@exemplo.com");
    await userEvent.type(screen.getByLabelText("Senha"), "errada");
    await userEvent.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("E-mail ou senha incorretos");
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
    expect(screen.getByLabelText("E-mail")).toHaveValue("ana@exemplo.com");
  });

  it("tem link para criar conta", () => {
    render(<FormularioLogin acao={vi.fn()} />);

    expect(screen.getByRole("link", { name: "Criar conta" })).toHaveAttribute("href", "/cadastro");
    expect(document.querySelector('input[name="proximo"]')).toBeNull();
  });
});
