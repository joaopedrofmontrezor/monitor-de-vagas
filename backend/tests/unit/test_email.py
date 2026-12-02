import smtplib
from dataclasses import dataclass

import pytest

from app.notificacoes.email import (
    LIMITE_DE_VAGAS,
    ClienteEmail,
    Email,
    ErroEmail,
    assunto_do_resumo,
    formatar_resumo,
)

EMAIL = Email("ana@exemplo.com", "Assunto", "texto", "<p>html</p>")


class SmtpFalso:
    instancias: list["SmtpFalso"] = []

    def __init__(self, host, porta, timeout=None, falhar=None):
        self.host, self.porta, self.timeout = host, porta, timeout
        self.chamadas: list[str] = []
        self.mensagens = []
        self.falhar = falhar
        SmtpFalso.instancias.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.chamadas.append("quit")

    def starttls(self):
        self.chamadas.append("starttls")

    def login(self, usuario, senha):
        self.chamadas.append(f"login {usuario}")

    def send_message(self, mensagem):
        if self.falhar:
            raise self.falhar
        self.mensagens.append(mensagem)


@pytest.fixture(autouse=True)
def limpar():
    SmtpFalso.instancias.clear()


def test_envia_texto_e_html_pelo_smtp():
    ClienteEmail("mailpit", 1025, "Monitor <a@b.c>", smtp=SmtpFalso).enviar(EMAIL)

    (smtp,) = SmtpFalso.instancias
    assert (smtp.host, smtp.porta, smtp.timeout) == ("mailpit", 1025, 10)
    assert smtp.chamadas == ["quit"]
    (mensagem,) = smtp.mensagens
    assert mensagem["From"] == "Monitor <a@b.c>"
    assert mensagem["To"] == "ana@exemplo.com"
    assert mensagem["Subject"] == "Assunto"
    partes = {p.get_content_type(): p.get_content() for p in mensagem.iter_parts()}
    assert partes["text/plain"].strip() == "texto"
    assert partes["text/html"].strip() == "<p>html</p>"


def test_starttls_e_login_quando_configurados():
    cliente = ClienteEmail(
        "smtp.exemplo.com", 587, "a@b.c", usuario="u", senha="s", starttls=True, smtp=SmtpFalso
    )

    cliente.enviar(EMAIL)

    assert SmtpFalso.instancias[0].chamadas == ["starttls", "login u", "quit"]


@pytest.mark.parametrize(
    "falha", [smtplib.SMTPAuthenticationError(535, b"senha-secreta errada"), OSError("recusado")]
)
def test_erro_do_smtp_vira_erro_email_sem_detalhes(falha):
    def smtp(host, porta, timeout=None):
        return SmtpFalso(host, porta, timeout, falhar=falha)

    cliente = ClienteEmail("smtp.exemplo.com", 587, "a@b.c", senha="senha-secreta", smtp=smtp)

    with pytest.raises(ErroEmail, match=r"smtp.exemplo.com:587") as exc_info:
        cliente.enviar(EMAIL)
    assert "senha-secreta" not in str(exc_info.value)
    assert exc_info.value.__cause__ is None


def test_sem_host_falha_logo():
    with pytest.raises(ValueError, match="SMTP_HOST"):
        ClienteEmail("", 1025, "a@b.c")


@dataclass
class VagaFake:
    titulo: str = "Estágio em Dados"
    url: str = "https://empresa.com/vagas/1"
    empresa: str | None = "ACME"
    cidade: str | None = "São Paulo - SP"
    remoto: bool = False


def test_assunto_no_singular_e_no_plural():
    assert assunto_do_resumo(1) == "1 vaga nova para o seu perfil"
    assert assunto_do_resumo(3) == "3 vagas novas para o seu perfil"


def test_formatar_resumo_lista_as_vagas_e_o_link_do_perfil():
    vagas = [VagaFake(), VagaFake(titulo="Estágio remoto", empresa=None, cidade=None, remoto=True)]

    email = formatar_resumo("ana@exemplo.com", vagas, "http://localhost:3000/")

    assert email.para == "ana@exemplo.com"
    assert email.assunto == "2 vagas novas para o seu perfil"
    bloco = "- Estágio em Dados (ACME)\n  São Paulo - SP\n  https://empresa.com/vagas/1"
    assert bloco in email.texto
    assert "- Estágio remoto\n  Remoto" in email.texto
    assert email.texto.endswith("pausar os alertas: http://localhost:3000/perfil")
    assert '<a href="https://empresa.com/vagas/1">Estágio em Dados</a>' in email.html
    assert 'href="http://localhost:3000/perfil"' in email.html


def test_formatar_resumo_escapa_html():
    vaga = VagaFake(titulo="Estágio <C++>", empresa="A&B", url='https://x.com/?a=1&b="2"')

    email = formatar_resumo("ana@exemplo.com", [vaga], "http://site")

    assert "Estágio &lt;C++&gt;" in email.html
    assert "(A&amp;B)" in email.html
    assert 'href="https://x.com/?a=1&amp;b=&quot;2&quot;"' in email.html
    assert "<C++>" not in email.html


def test_formatar_resumo_corta_listas_grandes():
    vagas = [VagaFake(titulo=f"Vaga {i}") for i in range(LIMITE_DE_VAGAS + 3)]

    email = formatar_resumo("ana@exemplo.com", vagas, "http://site")

    assert email.assunto == f"{LIMITE_DE_VAGAS + 3} vagas novas para o seu perfil"
    assert "Vaga 49" in email.texto
    assert "Vaga 50" not in email.texto
    assert "E mais 3 no site." in email.texto
    assert "E mais 3 no site." in email.html
