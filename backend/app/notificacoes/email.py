import html
import smtplib
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from email.message import EmailMessage

from app.notificacoes.telegram import VagaParaAlerta

LIMITE_DE_VAGAS = 50


class ErroEmail(Exception):
    pass


@dataclass(frozen=True)
class Email:
    para: str
    assunto: str
    texto: str
    html: str


class ClienteEmail:
    def __init__(
        self,
        host: str,
        porta: int,
        remetente: str,
        *,
        usuario: str = "",
        senha: str = "",
        starttls: bool = False,
        smtp: Callable[..., smtplib.SMTP] = smtplib.SMTP,
        timeout: float = 10,
    ) -> None:
        if not host:
            raise ValueError("SMTP_HOST vazio: configure o .env (ver README)")
        self._host = host
        self._porta = porta
        self._remetente = remetente
        self._usuario = usuario
        self._senha = senha
        self._starttls = starttls
        self._smtp = smtp
        self._timeout = timeout

    def enviar(self, email: Email) -> None:
        mensagem = EmailMessage()
        mensagem["From"] = self._remetente
        mensagem["To"] = email.para
        mensagem["Subject"] = email.assunto
        mensagem.set_content(email.texto)
        mensagem.add_alternative(email.html, subtype="html")
        try:
            with self._smtp(self._host, self._porta, timeout=self._timeout) as conexao:
                if self._starttls:
                    conexao.starttls()
                if self._usuario:
                    conexao.login(self._usuario, self._senha)
                conexao.send_message(mensagem)
        except (smtplib.SMTPException, OSError) as exc:
            raise ErroEmail(
                f"falha ao enviar e-mail por {self._host}:{self._porta} ({type(exc).__name__})"
            ) from None


def _local(vaga: VagaParaAlerta) -> str:
    locais = [x for x in (vaga.cidade, "Remoto" if vaga.remoto else None) if x]
    return " · ".join(locais) or "Local não informado"


def assunto_do_resumo(total: int) -> str:
    if total == 1:
        return "1 vaga nova para o seu perfil"
    return f"{total} vagas novas para o seu perfil"


def formatar_resumo(para: str, vagas: Sequence[VagaParaAlerta], site_url: str) -> Email:
    mostradas = list(vagas)[:LIMITE_DE_VAGAS]
    resto = len(vagas) - len(mostradas)
    perfil = f"{site_url.rstrip('/')}/perfil"

    linhas = ["Vagas que combinaram com o seu perfil nas últimas 24 horas:", ""]
    itens = []
    for vaga in mostradas:
        empresa = f" ({vaga.empresa})" if vaga.empresa else ""
        linhas += [f"- {vaga.titulo}{empresa}", f"  {_local(vaga)}", f"  {vaga.url}", ""]
        empresa_html = f" <span>({html.escape(vaga.empresa)})</span>" if vaga.empresa else ""
        itens.append(
            f'<li><a href="{html.escape(vaga.url, quote=True)}">{html.escape(vaga.titulo)}</a>'
            f"{empresa_html}<br><small>{html.escape(_local(vaga))}</small></li>"
        )
    if resto:
        linhas += [f"E mais {resto} no site.", ""]
        itens.append(f"<li>E mais {resto} no site.</li>")
    linhas.append(f"Para mudar o que você recebe ou pausar os alertas: {perfil}")

    corpo_html = (
        "<p>Vagas que combinaram com o seu perfil nas últimas 24 horas:</p>"
        f"<ul>{''.join(itens)}</ul>"
        f"<p><small>Para mudar o que você recebe ou pausar os alertas, abra o "
        f'<a href="{html.escape(perfil, quote=True)}">seu perfil</a>.</small></p>'
    )
    return Email(para, assunto_do_resumo(len(vagas)), "\n".join(linhas), corpo_html)
