import { describe, expect, it } from "vitest";

import { formatarData, formatarDataHora, formatarTotal, rotuloDoTipo } from "@/lib/formatar";

describe("formatarData", () => {
  it("formata no fuso de São Paulo", () => {
    expect(formatarData("2026-11-27T01:30:00Z")).toBe("26/11/2026");
    expect(formatarData("2026-11-10T09:00:00-03:00")).toBe("10/11/2026");
  });

  it("devolve null para vazio ou inválido", () => {
    expect(formatarData(null)).toBeNull();
    expect(formatarData("ontem")).toBeNull();
  });
});

describe("formatarTotal", () => {
  it("usa singular e plural", () => {
    expect(formatarTotal(1)).toBe("1 vaga encontrada");
    expect(formatarTotal(0)).toBe("0 vagas encontradas");
    expect(formatarTotal(1437)).toBe("1.437 vagas encontradas");
  });
});

describe("rotuloDoTipo", () => {
  it("só rotula o que não é estágio", () => {
    expect(rotuloDoTipo("estagio")).toBeNull();
    expect(rotuloDoTipo("junior")).toBe("Júnior");
    expect(rotuloDoTipo("edital")).toBe("Edital");
    expect(rotuloDoTipo("outro")).toBeNull();
  });
});

describe("formatarDataHora", () => {
  it("usa o horário de Brasília", () => {
    expect(formatarDataHora("2026-12-08T17:30:00Z")).toBe("08/12/2026 às 14:30");
  });

  it("vazio ou inválido vira null", () => {
    expect(formatarDataHora(null)).toBeNull();
    expect(formatarDataHora("ontem")).toBeNull();
  });
});
