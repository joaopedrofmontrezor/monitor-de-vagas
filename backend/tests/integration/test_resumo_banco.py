from contextlib import nullcontext
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.models import AlertaEnviado, Perfil, Vaga
from app.services import resumo
from app.services.resumo import ResultadoResumo, enviar_resumos, rodar_resumo
from app.worker import resumo as cli

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 9, 11, 0, tzinfo=UTC)


class Caixa:
    def __init__(self, falhar_para: set[str] | None = None) -> None:
        self.emails = []
        self.falhar_para = falhar_para or set()

    def __call__(self, email) -> None:
        if email.para in self.falhar_para:
            raise RuntimeError("SMTP recusou")
        self.emails.append(email)


@pytest.fixture
def cenario(sessao, criar_usuario):
    contador = iter(range(1, 1000))

    def _usuario(email="ana@exemplo.com", ativo=True):
        usuario = criar_usuario(email)
        sessao.add(Perfil(usuario_id=usuario.id, palavras_chave=["python"], ativo=ativo))
        sessao.flush()
        return usuario

    def _alerta(usuario, horas_atras=1, titulo=None, email_enviado_em=None):
        n = next(contador)
        vaga = Vaga(
            fonte="falso",
            titulo=titulo or f"Estágio em Python {n}",
            empresa="Acme",
            cidade="São Paulo - SP",
            url=f"https://exemplo.com/{n}",
            url_canonica=f"https://exemplo.com/{n}",
            chave_conteudo=f"{n:064d}",
        )
        sessao.add(vaga)
        sessao.flush()
        alerta = AlertaEnviado(
            usuario_id=usuario.id,
            vaga_id=vaga.id,
            criado_em=AGORA - timedelta(hours=horas_atras),
            email_enviado_em=email_enviado_em,
        )
        sessao.add(alerta)
        sessao.flush()
        return alerta

    return _usuario, _alerta


def test_um_email_por_usuario_com_as_vagas_do_dia(sessao, cenario):
    usuario, alerta = cenario
    ana, bia = usuario("ana@exemplo.com"), usuario("bia@exemplo.com")
    a1, a2 = alerta(ana, 2, "Estágio em Dados"), alerta(ana, 23, "Estágio em Python")
    b1 = alerta(bia, 5)
    caixa = Caixa()

    resultado = enviar_resumos(sessao, caixa, AGORA, "http://site")

    assert resultado == ResultadoResumo(usuarios=2, enviados=2, falhas=0, vagas=3)
    assert [(e.para, e.assunto) for e in caixa.emails] == [
        ("ana@exemplo.com", "2 vagas novas para o seu perfil"),
        ("bia@exemplo.com", "1 vaga nova para o seu perfil"),
    ]
    assert "Estágio em Dados" in caixa.emails[0].texto
    for item in (a1, a2, b1):
        sessao.refresh(item)
        assert item.email_enviado_em == AGORA


def test_usuario_sem_vaga_nova_no_dia_nao_recebe(sessao, cenario):
    usuario, alerta = cenario
    ana = usuario()
    usuario("bia@exemplo.com")
    alerta(ana, horas_atras=25)
    caixa = Caixa()

    assert enviar_resumos(sessao, caixa, AGORA) == ResultadoResumo()
    assert caixa.emails == []


def test_rodar_de_novo_nao_repete_o_email(sessao, cenario):
    usuario, alerta = cenario
    ana = usuario()
    alerta(ana)
    caixa = Caixa()

    enviar_resumos(sessao, caixa, AGORA)
    segunda = enviar_resumos(sessao, caixa, AGORA + timedelta(hours=1))

    assert len(caixa.emails) == 1
    assert segunda == ResultadoResumo()


def test_ja_enviado_ou_perfil_pausado_fica_de_fora(sessao, cenario):
    usuario, alerta = cenario
    ana, pausada = usuario("ana@exemplo.com"), usuario("pausada@exemplo.com", ativo=False)
    alerta(ana, email_enviado_em=AGORA - timedelta(hours=1))
    alerta(pausada)
    caixa = Caixa()

    assert enviar_resumos(sessao, caixa, AGORA).usuarios == 0
    assert caixa.emails == []


def test_falha_de_um_nao_para_os_outros_e_fica_para_depois(sessao, cenario):
    usuario, alerta = cenario
    ana, bia = usuario("ana@exemplo.com"), usuario("bia@exemplo.com")
    falhou, saiu = alerta(ana), alerta(bia)
    caixa = Caixa(falhar_para={"ana@exemplo.com"})

    resultado = enviar_resumos(sessao, caixa, AGORA)

    assert resultado == ResultadoResumo(usuarios=2, enviados=1, falhas=1, vagas=1)
    sessao.refresh(falhou)
    sessao.refresh(saiu)
    assert falhou.email_enviado_em is None
    assert saiu.email_enviado_em == AGORA

    enviar_resumos(sessao, Caixa(), AGORA + timedelta(hours=1))
    sessao.refresh(falhou)
    assert falhou.email_enviado_em is not None


def test_rodar_resumo_sem_smtp_nao_faz_nada():
    def fabrica():
        raise AssertionError("não devia abrir sessão")

    assert rodar_resumo(fabrica, None) == ResultadoResumo()


def test_erro_no_banco_nao_derruba_o_worker(caplog):
    def fabrica():
        raise RuntimeError("banco fora do ar")

    assert rodar_resumo(fabrica, Caixa()) == ResultadoResumo(erro="RuntimeError")
    assert "resumo diário" in caplog.text


def test_cli_manda_na_hora(sessao, cenario, capsys, monkeypatch):
    usuario, alerta = cenario
    alerta(usuario(), horas_atras=0)
    monkeypatch.setattr(resumo, "agora_utc", lambda: AGORA)
    caixa = Caixa()

    codigo = cli.main([], fabrica_sessao=lambda: nullcontext(sessao), enviar=caixa)

    assert codigo == 0
    assert len(caixa.emails) == 1
    assert "resumo: 1 e-mails enviados (1 vagas), 0 falhas" in capsys.readouterr().out
    assert sessao.scalar(select(AlertaEnviado.email_enviado_em)) is not None


def test_cli_sem_smtp_avisa(monkeypatch, capsys):
    monkeypatch.setattr(resumo.settings, "smtp_host", "")

    assert cli.main([]) == 1
    assert "SMTP_HOST" in capsys.readouterr().out


def test_cli_com_falha_sai_com_1(sessao, cenario, capsys, monkeypatch):
    usuario, alerta = cenario
    alerta(usuario(), horas_atras=0)
    monkeypatch.setattr(resumo, "agora_utc", lambda: AGORA)

    codigo = cli.main(
        [], fabrica_sessao=lambda: nullcontext(sessao), enviar=Caixa({"ana@exemplo.com"})
    )

    assert codigo == 1
    assert "1 falhas" in capsys.readouterr().out


def test_enviador_padrao_usa_o_smtp_do_env(monkeypatch):
    monkeypatch.setattr(resumo.settings, "smtp_host", "mailpit")

    enviar = resumo.enviador_padrao()

    assert enviar is not None
    assert enviar.__self__._host == "mailpit"


def test_cli_com_erro_no_banco_avisa_e_sai_com_1(capsys):
    def fabrica():
        raise RuntimeError("coluna email_enviado_em não existe")

    assert cli.main([], fabrica_sessao=fabrica, enviar=Caixa()) == 1
    assert "alembic upgrade head" in capsys.readouterr().out
