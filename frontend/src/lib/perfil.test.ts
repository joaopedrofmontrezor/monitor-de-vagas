import { describe, expect, it, vi } from "vitest";

import { ErroApi } from "@/lib/api";
import {
  dadosDoFormulario,
  errosDoPerfil,
  jaTem,
  lerPerfil,
  paraDados,
  salvarPerfil,
  validarPerfil,
} from "@/lib/perfil";
import type { DadosDoPerfil, Perfil } from "@/types/perfil";

const BASE = "http://api.teste";

const PERFIL: Perfil = {
  area: null,
  palavras_chave: ["python", "dados"],
  cidade: "São Paulo - SP",
  aceita_remoto: true,
  tipo: "estagio",
  ativo: true,
  configurado: true,
  atualizado_em: "2026-12-08T12:00:00Z",
};

const DADOS: DadosDoPerfil = paraDados(PERFIL);

function resposta(status: number, corpo: unknown): Response {
  return new Response(corpo === null ? null : JSON.stringify(corpo), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function formulario(campos: [string, string][]): FormData {
  const dados = new FormData();
  for (const [campo, valor] of campos) dados.append(campo, valor);
  return dados;
}

describe("dadosDoFormulario", () => {
  it("lê todos os campos e limpa espaços", () => {
    const dados = dadosDoFormulario(
      formulario([
        ["palavras_chave", " python "],
        ["palavras_chave", "  "],
        ["palavras_chave", "ciência   de dados"],
        ["cidade", "  sp "],
        ["tipo", "junior"],
        ["aceita_remoto", "on"],
      ]),
    );

    expect(dados).toEqual({
      palavras_chave: ["python", "ciência de dados"],
      cidade: "sp",
      area: null,
      aceita_remoto: true,
      ativo: false,
      tipo: "junior",
    });
  });

  it("cidade vazia vira null e tipo desconhecido vira estágio", () => {
    const dados = dadosDoFormulario(formulario([["cidade", " "], ["tipo", "senior"], ["area", "Dados"]]));

    expect(dados.cidade).toBeNull();
    expect(dados.tipo).toBe("estagio");
    expect(dados.area).toBe("Dados");
  });
});

describe("validarPerfil", () => {
  it("aceita o perfil normal", () => {
    expect(validarPerfil(DADOS)).toEqual({});
  });

  it("aponta palavras demais, palavra longa e cidade longa", () => {
    const muitas = Array.from({ length: 11 }, (_, i) => `p${i}`);
    expect(validarPerfil({ ...DADOS, palavras_chave: muitas }).palavras_chave).toMatch("até 10");
    expect(validarPerfil({ ...DADOS, palavras_chave: ["x".repeat(41)] }).palavras_chave).toBeDefined();
    expect(validarPerfil({ ...DADOS, cidade: "x".repeat(121) })).toEqual({
      cidade: "A cidade pode ter até 120 caracteres.",
    });
  });
});

describe("jaTem", () => {
  it("compara sem acento e sem maiúscula", () => {
    expect(jaTem(["Estágio"], "estagio")).toBe(true);
    expect(jaTem(["python"], "java")).toBe(false);
  });
});

describe("errosDoPerfil", () => {
  it("422 da API vira erro em cada campo certo", async () => {
    const corpo = {
      detail: [
        { loc: ["body", "palavras_chave"], msg: "List should have at most 10 items" },
        { loc: ["body", "palavras_chave", 3], msg: "String should have at most 40 characters" },
        { loc: ["body", "cidade"], msg: "String should have at most 120 characters" },
        { loc: ["body", "tipo"], msg: "Value error" },
      ],
    };

    expect(await errosDoPerfil(resposta(422, corpo))).toEqual({
      palavras_chave: "Use até 10 palavras-chave de até 40 caracteres.",
      cidade: "A cidade pode ter até 120 caracteres.",
      tipo: "Escolha estágio ou júnior.",
    });
  });

  it("422 de campo desconhecido e outros erros viram erro geral", async () => {
    expect(await errosDoPerfil(resposta(422, { detail: [{ loc: ["body", "ativo"] }] }))).toEqual({
      geral: "A API respondeu com erro 422. Tente de novo.",
    });
    expect(await errosDoPerfil(resposta(500, null))).toEqual({
      geral: "A API respondeu com erro 500. Tente de novo.",
    });
  });
});

describe("lerPerfil", () => {
  it("repassa o cookie", async () => {
    const buscar = vi.fn<typeof fetch>().mockResolvedValue(resposta(200, PERFIL));

    expect(await lerPerfil("tok", { baseUrl: BASE, fetch: buscar })).toEqual(PERFIL);
    const [url, init] = buscar.mock.calls[0];
    expect(url).toBe(`${BASE}/perfil`);
    expect(new Headers(init?.headers).get("Cookie")).toBe("sessao=tok");
  });

  it("401 vira null e outros erros viram ErroApi", async () => {
    expect(await lerPerfil("tok", { fetch: vi.fn<typeof fetch>().mockResolvedValue(resposta(401, {})) })).toBeNull();
    await expect(
      lerPerfil("tok", { fetch: vi.fn<typeof fetch>().mockResolvedValue(resposta(500, {})) }),
    ).rejects.toBeInstanceOf(ErroApi);
    await expect(
      lerPerfil("tok", { fetch: vi.fn<typeof fetch>().mockRejectedValue(new Error()) }),
    ).rejects.toThrow("Ela está no ar?");
  });
});

describe("salvarPerfil", () => {
  it("faz PUT com o JSON e devolve o perfil salvo", async () => {
    const buscar = vi.fn<typeof fetch>().mockResolvedValue(resposta(200, PERFIL));

    expect(await salvarPerfil("tok", DADOS, { baseUrl: BASE, fetch: buscar })).toEqual({
      ok: true,
      perfil: PERFIL,
    });
    const [url, init] = buscar.mock.calls[0];
    expect(url).toBe(`${BASE}/perfil`);
    expect(init?.method).toBe("PUT");
    expect(JSON.parse(String(init?.body))).toEqual(DADOS);
    expect(new Headers(init?.headers).get("Content-Type")).toBe("application/json");
  });

  it("422 vira erro de campo, 401 avisa a sessão e falha de rede vira erro geral", async () => {
    const com422 = vi
      .fn<typeof fetch>()
      .mockResolvedValue(resposta(422, { detail: [{ loc: ["body", "cidade"] }] }));
    expect(await salvarPerfil("tok", DADOS, { fetch: com422 })).toEqual({
      ok: false,
      erros: { cidade: "A cidade pode ter até 120 caracteres." },
    });

    const com401 = vi.fn<typeof fetch>().mockResolvedValue(resposta(401, {}));
    expect(await salvarPerfil("tok", DADOS, { fetch: com401 })).toMatchObject({
      ok: false,
      sessaoExpirada: true,
    });

    const fora = vi.fn<typeof fetch>().mockRejectedValue(new TypeError("fetch failed"));
    expect(await salvarPerfil("tok", DADOS, { fetch: fora })).toEqual({
      ok: false,
      erros: { geral: "Não foi possível falar com a API. Ela está no ar?" },
    });
  });
});
