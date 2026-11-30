export const COOKIE_SESSAO = "sessao";
export const DESTINO_PADRAO = "/perfil";
export const ROTAS_PROTEGIDAS = ["/perfil"];

export type CookieDaApi = {
  valor: string;
  maxAge?: number;
};

export function lerCookieDaSessao(cabecalhos: string[]): CookieDaApi | null {
  for (const cabecalho of cabecalhos) {
    const [par, ...atributos] = cabecalho.split(";").map((parte) => parte.trim());
    const separador = par.indexOf("=");
    if (separador < 0 || par.slice(0, separador) !== COOKIE_SESSAO) continue;
    const valor = par.slice(separador + 1).replace(/^"|"$/g, "");
    if (!valor) return null;
    const maxAge = atributos
      .map((atributo) => /^max-age=(\d+)$/i.exec(atributo)?.[1])
      .find((numero) => numero !== undefined);
    return maxAge === undefined ? { valor } : { valor, maxAge: Number(maxAge) };
  }
  return null;
}

export function destinoSeguro(proximo: unknown): string {
  if (typeof proximo !== "string") return DESTINO_PADRAO;
  if (!proximo.startsWith("/") || proximo.startsWith("//") || proximo.includes("\\")) {
    return DESTINO_PADRAO;
  }
  return proximo;
}

export function precisaDeLogin(caminho: string): boolean {
  return ROTAS_PROTEGIDAS.some((rota) => caminho === rota || caminho.startsWith(`${rota}/`));
}

export function urlDeLogin(caminho: string): string {
  return `/login?${new URLSearchParams({ proximo: caminho }).toString()}`;
}
