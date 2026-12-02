import { describe, expect, it, vi } from "vitest";

import { diasComZeros } from "@/components/teste-estatisticas";
import { ErroApi } from "@/lib/api";
import {
  buscarEstatisticas,
  grupos,
  percentual,
  rotuloDaFonte,
  rotuloDoTipoNoPainel,
  serieDiaria,
  totalDosUltimosDias,
} from "@/lib/estatisticas";

describe("buscarEstatisticas", () => {
  it("chama o /stats sem cache", async () => {
    const buscar = vi.fn<typeof fetch>().mockResolvedValue(Response.json({ total_vagas: 1 }));

    expect(await buscarEstatisticas({ baseUrl: "http://api.teste", fetch: buscar })).toEqual({
      total_vagas: 1,
    });
    const [url, init] = buscar.mock.calls[0];
    expect(url).toBe("http://api.teste/stats");
    expect(init?.cache).toBe("no-store");
  });

  it("erro da API e API fora do ar viram ErroApi", async () => {
    const com500 = vi.fn<typeof fetch>().mockResolvedValue(new Response(null, { status: 500 }));
    await expect(buscarEstatisticas({ fetch: com500 })).rejects.toThrow("erro 500");

    const fora = vi.fn<typeof fetch>().mockRejectedValue(new TypeError("fetch failed"));
    await expect(buscarEstatisticas({ fetch: fora })).rejects.toBeInstanceOf(ErroApi);
  });
});

describe("transformações", () => {
  it("serieDiaria usa dia/mês sem mexer no fuso", () => {
    expect(serieDiaria([{ dia: "2026-12-01", total: 3 }])).toEqual([{ rotulo: "01/12", total: 3 }]);
  });

  it("grupos tira os zeros, traduz e ordena do maior para o menor", () => {
    const itens = [
      { nome: "estagio", total: 26 },
      { nome: "edital", total: 0 },
      { nome: "junior", total: 34 },
    ];

    expect(grupos(itens, rotuloDoTipoNoPainel)).toEqual([
      { rotulo: "Júnior", total: 34 },
      { rotulo: "Estágio", total: 26 },
    ]);
  });

  it("empate em grupos fica em ordem alfabética", () => {
    expect(grupos([{ nome: "b", total: 1 }, { nome: "a", total: 1 }]).map((g) => g.rotulo)).toEqual([
      "a",
      "b",
    ]);
  });

  it("rótulos desconhecidos passam como vieram", () => {
    expect(rotuloDaFonte("github")).toBe("GitHub");
    expect(rotuloDaFonte("lever")).toBe("lever");
    expect(rotuloDoTipoNoPainel("outro")).toBe("outro");
  });

  it("soma os últimos dias e calcula percentuais", () => {
    expect(totalDosUltimosDias(diasComZeros([5, 0, 2]), 7)).toBe(7);
    expect(totalDosUltimosDias(diasComZeros([5, 0, 2]), 2)).toBe(2);
    expect(percentual(1, 3)).toBe("33%");
    expect(percentual(0, 0)).toBe("0%");
  });
});
