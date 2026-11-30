import { describe, expect, it, vi } from "vitest";

import { ErroApi } from "@/lib/api";
import { cadastrar, entrar, sair, temErros, usuarioAtual, validarCadastro } from "@/lib/auth";

const BASE = "http://api.teste";

function resposta(status: number, corpo: unknown, cabecalhos: HeadersInit = {}): Response {
  return new Response(corpo === null ? null : JSON.stringify(corpo), {
    status,
    headers: { "Content-Type": "application/json", ...cabecalhos },
  });
}

function falso(...respostas: Response[]) {
  const buscar = vi.fn<typeof fetch>();
  for (const r of respostas) buscar.mockResolvedValueOnce(r);
  return buscar;
}

const USUARIO = {
  id: 1,
  email: "ana@exemplo.com",
  telegram_vinculado: false,
  criado_em: "2026-12-07T12:00:00Z",
};

describe("validarCadastro", () => {
  it("aceita dados bons", () => {
    const erros = validarCadastro({ email: "ana@exemplo.com", senha: "12345678", confirmacao: "12345678" });

    expect(temErros(erros)).toBe(false);
  });

  it("aponta cada campo com problema", () => {
    expect(validarCadastro({ email: "ana", senha: "123", confirmacao: "" })).toEqual({
      email: "Informe um e-mail válido.",
      senha: "A senha precisa ter de 8 a 128 caracteres.",
    });
    expect(
      validarCadastro({ email: "ana@exemplo.com", senha: "12345678", confirmacao: "87654321" }),
    ).toEqual({ confirmacao: "As senhas não são iguais." });
  });
});

describe("cadastrar", () => {
  it("manda o JSON para a API", async () => {
    const buscar = falso(resposta(201, USUARIO));

    expect(await cadastrar("ana@exemplo.com", "12345678", { baseUrl: BASE, fetch: buscar })).toEqual({
      ok: true,
    });
    const [url, init] = buscar.mock.calls[0];
    expect(url).toBe(`${BASE}/auth/cadastro`);
    expect(init?.method).toBe("POST");
    expect(JSON.parse(String(init?.body))).toEqual({ email: "ana@exemplo.com", senha: "12345678" });
  });

  it("e-mail repetido vira erro no campo de e-mail", async () => {
    const buscar = falso(resposta(409, { detail: "E-mail já cadastrado" }));

    expect(await cadastrar("ana@exemplo.com", "12345678", { baseUrl: BASE, fetch: buscar })).toEqual({
      ok: false,
      erros: { email: "E-mail já cadastrado" },
    });
  });

  it("422 da API vira erro no campo certo", async () => {
    const buscar = falso(
      resposta(422, { detail: [{ loc: ["body", "senha"], msg: "String should have..." }] }),
    );

    const resultado = await cadastrar("ana@exemplo.com", "1", { baseUrl: BASE, fetch: buscar });

    expect(resultado).toEqual({
      ok: false,
      erros: { senha: "A senha precisa ter de 8 a 128 caracteres." },
    });
  });

  it("API fora do ar vira erro geral", async () => {
    const buscar = vi.fn<typeof fetch>().mockRejectedValue(new TypeError("fetch failed"));

    const resultado = await cadastrar("ana@exemplo.com", "12345678", { baseUrl: BASE, fetch: buscar });

    expect(resultado).toEqual({
      ok: false,
      erros: { geral: "Não foi possível falar com a API. Ela está no ar?" },
    });
  });

  it("erro inesperado mostra o status", async () => {
    const buscar = falso(resposta(500, null));

    expect(await cadastrar("a@b.co", "12345678", { baseUrl: BASE, fetch: buscar })).toEqual({
      ok: false,
      erros: { geral: "A API respondeu com erro 500. Tente de novo." },
    });
  });
});

describe("entrar", () => {
  it("devolve o token do Set-Cookie", async () => {
    const buscar = falso(
      resposta(200, USUARIO, { "Set-Cookie": "sessao=tok.en.jwt; HttpOnly; Max-Age=86400; Path=/" }),
    );

    expect(await entrar("ana@exemplo.com", "12345678", { baseUrl: BASE, fetch: buscar })).toEqual({
      ok: true,
      sessao: { valor: "tok.en.jwt", maxAge: 86400 },
    });
    expect(buscar.mock.calls[0][0]).toBe(`${BASE}/auth/login`);
  });

  it("senha errada vira erro geral", async () => {
    const buscar = falso(resposta(401, { detail: "E-mail ou senha incorretos" }));

    expect(await entrar("ana@exemplo.com", "x", { baseUrl: BASE, fetch: buscar })).toEqual({
      ok: false,
      erros: { geral: "E-mail ou senha incorretos" },
    });
  });

  it("200 sem cookie é tratado como erro", async () => {
    const buscar = falso(resposta(200, USUARIO));

    expect(await entrar("ana@exemplo.com", "12345678", { baseUrl: BASE, fetch: buscar })).toEqual({
      ok: false,
      erros: { geral: "A API não devolveu a sessão." },
    });
  });
});

describe("usuarioAtual", () => {
  it("repassa o cookie para a API", async () => {
    const buscar = falso(resposta(200, USUARIO));

    expect(await usuarioAtual("tok", { baseUrl: BASE, fetch: buscar })).toEqual(USUARIO);
    const [url, init] = buscar.mock.calls[0];
    expect(url).toBe(`${BASE}/auth/eu`);
    expect(new Headers(init?.headers).get("Cookie")).toBe("sessao=tok");
  });

  it("401 vira null", async () => {
    expect(await usuarioAtual("tok", { baseUrl: BASE, fetch: falso(resposta(401, {})) })).toBeNull();
  });

  it("outros erros viram ErroApi", async () => {
    await expect(
      usuarioAtual("tok", { baseUrl: BASE, fetch: falso(resposta(503, {})) }),
    ).rejects.toBeInstanceOf(ErroApi);
    await expect(
      usuarioAtual("tok", { baseUrl: BASE, fetch: vi.fn<typeof fetch>().mockRejectedValue(new Error()) }),
    ).rejects.toThrow("Ela está no ar?");
  });
});

describe("sair", () => {
  it("avisa a API e não quebra se ela estiver fora", async () => {
    const buscar = falso(new Response(null, { status: 204 }));
    await sair("tok", { baseUrl: BASE, fetch: buscar });
    expect(buscar.mock.calls[0][0]).toBe(`${BASE}/auth/logout`);

    await expect(
      sair("tok", { baseUrl: BASE, fetch: vi.fn<typeof fetch>().mockRejectedValue(new Error()) }),
    ).resolves.toBeUndefined();
  });
});
