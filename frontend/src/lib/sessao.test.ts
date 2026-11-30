import { describe, expect, it } from "vitest";

import { destinoSeguro, lerCookieDaSessao, precisaDeLogin, urlDeLogin } from "@/lib/sessao";

describe("lerCookieDaSessao", () => {
  it("acha o cookie da sessão e o Max-Age", () => {
    const cabecalhos = [
      "outro=1; Path=/",
      "sessao=abc.def.ghi; HttpOnly; Max-Age=86400; Path=/; SameSite=lax",
    ];

    expect(lerCookieDaSessao(cabecalhos)).toEqual({ valor: "abc.def.ghi", maxAge: 86400 });
  });

  it("funciona sem Max-Age", () => {
    expect(lerCookieDaSessao(["sessao=abc; HttpOnly"])).toEqual({ valor: "abc" });
  });

  it("devolve null sem cookie ou com cookie apagado", () => {
    expect(lerCookieDaSessao([])).toBeNull();
    expect(lerCookieDaSessao(["outro=1"])).toBeNull();
    expect(lerCookieDaSessao(['sessao=""; Max-Age=0'])).toBeNull();
    expect(lerCookieDaSessao(["sessaox=1"])).toBeNull();
  });
});

describe("destinoSeguro", () => {
  it("aceita caminhos do próprio site", () => {
    expect(destinoSeguro("/perfil")).toBe("/perfil");
    expect(destinoSeguro("/vagas?q=dados")).toBe("/vagas?q=dados");
  });

  it("recusa endereço de fora e cai no perfil", () => {
    expect(destinoSeguro("https://golpe.com")).toBe("/perfil");
    expect(destinoSeguro("//golpe.com")).toBe("/perfil");
    expect(destinoSeguro("/\\golpe.com")).toBe("/perfil");
    expect(destinoSeguro(null)).toBe("/perfil");
    expect(destinoSeguro(undefined)).toBe("/perfil");
  });
});

describe("precisaDeLogin", () => {
  it("protege o perfil e o que vier abaixo dele", () => {
    expect(precisaDeLogin("/perfil")).toBe(true);
    expect(precisaDeLogin("/perfil/telegram")).toBe(true);
    expect(precisaDeLogin("/perfilx")).toBe(false);
    expect(precisaDeLogin("/vagas")).toBe(false);
    expect(precisaDeLogin("/login")).toBe(false);
  });
});

describe("urlDeLogin", () => {
  it("guarda para onde voltar", () => {
    expect(urlDeLogin("/perfil")).toBe("/login?proximo=%2Fperfil");
  });
});
