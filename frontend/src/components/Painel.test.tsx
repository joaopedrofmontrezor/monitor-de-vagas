import { render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { CarregandoPainel } from "@/components/Estados";
import { Painel } from "@/components/Painel";
import { criarEstatisticas, diasComZeros } from "@/components/teste-estatisticas";
import { ErroApi } from "@/lib/api";
import type { Estatisticas } from "@/types/estatisticas";

async function renderizar(buscar: () => Promise<Estatisticas>) {
  render(await Painel({ buscar }));
}

function valorDoCartao(rotulo: string) {
  return screen.getByText(rotulo).nextElementSibling?.textContent;
}

describe("Painel", () => {
  it("mostra os cartões com os totais e a última coleta", async () => {
    await renderizar(vi.fn().mockResolvedValue(criarEstatisticas({ total_vagas: 1234 })));

    expect(valorDoCartao("Vagas coletadas")).toBe("1.234");
    expect(screen.getByText("60 nos últimos 7 dias")).toBeInTheDocument();
    expect(valorDoCartao("Alertas enviados")).toBe("3");
    expect(valorDoCartao("Usuários")).toBe("2");
    expect(screen.getByText("Última coleta: 08/12/2026 às 14:30.")).toBeInTheDocument();
  });

  it("os gráficos têm uma tabela com os mesmos dados para leitores de tela", async () => {
    await renderizar(vi.fn().mockResolvedValue(criarEstatisticas()));

    const porDia = screen.getByRole("table", { name: "Vagas novas por dia (últimos 30 dias)" });
    expect(within(porDia).getAllByRole("row")).toHaveLength(31);
    expect(within(porDia).getByRole("rowheader", { name: "08/12" })).toBeInTheDocument();

    const porArea = screen.getByRole("table", { name: "Vagas por área" });
    const linhas = within(porArea).getAllByRole("row").slice(1);
    expect(linhas.map((l) => l.textContent)).toEqual(["Desenvolvimento30", "Dados18", "Outras12"]);
  });

  it("mostra tipo e fonte com percentual", async () => {
    await renderizar(vi.fn().mockResolvedValue(criarEstatisticas()));

    const tipo = screen.getByRole("heading", { name: "Por tipo" }).parentElement as HTMLElement;
    expect(within(tipo).getByText("Júnior")).toBeInTheDocument();
    expect(within(tipo).getByText("34 (57%)")).toBeInTheDocument();
    const fonte = screen.getByRole("heading", { name: "Por fonte" }).parentElement as HTMLElement;
    expect(within(fonte).getByText("GitHub")).toBeInTheDocument();
  });

  it("primeiro uso: sem vagas mostra zeros e o aviso, sem gráficos", async () => {
    const vazio = criarEstatisticas({
      total_vagas: 0,
      total_alertas: 0,
      total_usuarios: 0,
      ultima_coleta: null,
      vagas_por_dia: diasComZeros(),
      vagas_por_fonte: [],
      vagas_por_tipo: [],
      vagas_por_area: [],
    });

    await renderizar(vi.fn().mockResolvedValue(vazio));

    expect(valorDoCartao("Vagas coletadas")).toBe("0");
    expect(screen.getByText("Nenhuma coleta terminou ainda.")).toBeInTheDocument();
    expect(screen.getByText("Ainda não há vagas para mostrar.")).toBeInTheDocument();
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });

  it("mostra o erro da API", async () => {
    await renderizar(vi.fn().mockRejectedValue(new ErroApi("A API respondeu com erro 503.", 503)));

    const alerta = screen.getByRole("alert");
    expect(alerta).toHaveTextContent("Não deu para carregar o painel.");
    expect(alerta).toHaveTextContent("A API respondeu com erro 503.");
  });

  it("erro desconhecido vira mensagem genérica", async () => {
    await renderizar(vi.fn().mockRejectedValue(new Error("boom")));

    expect(screen.getByRole("alert")).toHaveTextContent("Erro inesperado.");
  });

  it("carregando avisa leitores de tela", () => {
    render(<CarregandoPainel />);

    expect(screen.getByRole("status")).toHaveTextContent("Carregando o painel...");
  });
});
