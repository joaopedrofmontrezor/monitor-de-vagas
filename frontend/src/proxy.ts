import { NextResponse, type NextRequest } from "next/server";

import { COOKIE_SESSAO, precisaDeLogin, urlDeLogin } from "@/lib/sessao";

export function proxy(requisicao: NextRequest) {
  const { pathname } = requisicao.nextUrl;
  if (precisaDeLogin(pathname) && !requisicao.cookies.has(COOKIE_SESSAO)) {
    return NextResponse.redirect(new URL(urlDeLogin(pathname), requisicao.url));
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/perfil/:path*"],
};
