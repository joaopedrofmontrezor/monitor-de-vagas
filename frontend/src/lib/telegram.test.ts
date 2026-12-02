import { describe, expect, it, vi } from "vitest";

import { desconectarTelegram, gerarCodigoTelegram, horaDeExpirar } from "@/lib/telegram";

const BASE = "http://api.teste";
const CODIGO = {
  codigo: "123456",
  expira_em: "2026-12-08T18:40:00Z",
  bot: "MonitorDeVagasBot",
  link: "https://t.me/MonitorDeVagasBot?start=123456",
};

describe("gerarCodigoTelegram", () => {
  it("faz POST com o cookie e devolve o código", async () => {
    const buscar = vi.fn<typeof fetch>().mockResolvedValue(Response.json(CODIGO));

    expect(await gerarCodigoTelegram("tok", { baseUrl: BASE, fetch: buscar })).toEqual({
      ok: true,
      codigo: CODIGO,
    });
    const [url, init] = buscar.mock.calls[0];
    expect(url).toBe(`${BASE}/telegram/codigo`);
    expect(init?.method).toBe("POST");
    expect(new Headers(init?.headers).get("Cookie")).toBe("sessao=tok");
  });

  it("mostra a mensagem da API quando o Telegram não está configurado", async () => {
    const buscar = vi
      .fn<typeof fetch>()
      .mockResolvedValue(Response.json({ detail: "O Telegram não está configurado no servidor" }, { status: 503 }));

    expect(await gerarCodigoTelegram("tok", { fetch: buscar })).toEqual({
      ok: false,
      erro: "O Telegram não está configurado no servidor",
    });
  });

  it("401, erro sem detalhe e API fora do ar", async () => {
    const com401 = vi.fn<typeof fetch>().mockResolvedValue(new Response(null, { status: 401 }));
    expect(await gerarCodigoTelegram("tok", { fetch: com401 })).toMatchObject({ sessaoExpirada: true });

    const com500 = vi.fn<typeof fetch>().mockResolvedValue(new Response("x", { status: 500 }));
    expect(await gerarCodigoTelegram("tok", { fetch: com500 })).toEqual({
      ok: false,
      erro: "A API respondeu com erro 500.",
    });

    const fora = vi.fn<typeof fetch>().mockRejectedValue(new TypeError("fetch failed"));
    expect(await gerarCodigoTelegram("tok", { fetch: fora })).toMatchObject({ ok: false });
  });
});

describe("desconectarTelegram", () => {
  it("faz DELETE e diz se deu certo", async () => {
    const buscar = vi.fn<typeof fetch>().mockResolvedValue(new Response(null, { status: 204 }));

    expect(await desconectarTelegram("tok", { baseUrl: BASE, fetch: buscar })).toBe(true);
    expect(buscar.mock.calls[0][0]).toBe(`${BASE}/telegram`);
    expect(buscar.mock.calls[0][1]?.method).toBe("DELETE");
    expect(
      await desconectarTelegram("tok", { fetch: vi.fn<typeof fetch>().mockRejectedValue(new Error()) }),
    ).toBe(false);
  });
});

describe("horaDeExpirar", () => {
  it("mostra a hora de Brasília", () => {
    expect(horaDeExpirar("2026-12-08T18:40:00Z")).toBe("15:40");
  });
});
