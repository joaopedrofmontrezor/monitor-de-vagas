import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { BlocoTelegram } from "@/components/BlocoTelegram";
import type { EstadoDoCodigo } from "@/types/perfil";

const atualizar = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ refresh: atualizar }) }));

const CODIGO = {
  codigo: "123456",
  expira_em: "2026-12-08T18:40:00Z",
  bot: "MonitorDeVagasBot",
  link: "https://t.me/MonitorDeVagasBot?start=123456",
};

function renderizar(acaoGerar: () => Promise<EstadoDoCodigo>, vinculado = false) {
  const acaoDesconectar = vi.fn(async () => undefined);
  render(<BlocoTelegram vinculado={vinculado} acaoGerar={acaoGerar} acaoDesconectar={acaoDesconectar} />);
  return acaoDesconectar;
}

describe("BlocoTelegram", () => {
  it("gera o código e mostra o link do bot e a validade", async () => {
    renderizar(vi.fn(async () => ({ codigo: CODIGO })));

    await userEvent.click(screen.getByRole("button", { name: "Gerar código" }));

    expect(await screen.findByText("123456")).toBeInTheDocument();
    expect(screen.getByText("Vale até 15:40 (10 minutos).")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Abrir @MonitorDeVagasBot no Telegram" })).toHaveAttribute(
      "href",
      CODIGO.link,
    );
    expect(screen.getByRole("button", { name: "Gerar outro código" })).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Já mandei, atualizar" }));
    expect(atualizar).toHaveBeenCalled();
  });

  it("sem usuário do bot, ensina o /start", async () => {
    renderizar(vi.fn(async () => ({ codigo: { ...CODIGO, bot: null, link: null } })));

    await userEvent.click(screen.getByRole("button", { name: "Gerar código" }));

    expect(await screen.findByText("/start 123456")).toBeInTheDocument();
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
  });

  it("mostra o erro da API", async () => {
    renderizar(vi.fn(async () => ({ codigo: null, erro: "O Telegram não está configurado no servidor" })));

    await userEvent.click(screen.getByRole("button", { name: "Gerar código" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("não está configurado");
  });

  it("conectado: mostra o estado e permite desconectar", async () => {
    const acaoGerar = vi.fn();
    const acaoDesconectar = renderizar(acaoGerar, true);

    expect(screen.getByText(/Telegram conectado/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Gerar código" })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Desconectar" }));

    await vi.waitFor(() => expect(acaoDesconectar).toHaveBeenCalled());
    expect(acaoGerar).not.toHaveBeenCalled();
  });
});
