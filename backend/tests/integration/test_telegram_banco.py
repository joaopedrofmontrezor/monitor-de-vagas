from contextlib import nullcontext
from datetime import UTC, datetime, timedelta

import pytest

from app.api.routes import telegram as rota
from app.services import vinculo_telegram
from app.services.vinculo_telegram import (
    RESPOSTA_EXPIRADO,
    RESPOSTA_INVALIDO,
    RESPOSTA_MUITAS_TENTATIVAS,
    RESPOSTA_VINCULADO,
    Vinculador,
    gerar_codigo,
    vincular,
)

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)


class BotFalso:
    def __init__(self, *textos: str, chat_id: int = 777) -> None:
        self.updates = [
            {"update_id": i, "message": {"chat": {"id": chat_id, "type": "private"}, "text": t}}
            for i, t in enumerate(textos, start=1)
        ]
        self.enviadas: list[tuple[int, str]] = []

    def atualizacoes(self, offset=None):
        return [u for u in self.updates if offset is None or u["update_id"] >= offset]

    def enviar(self, chat_id, texto):
        self.enviadas.append((chat_id, texto))


@pytest.fixture
def com_token(monkeypatch):
    monkeypatch.setattr(rota.settings, "telegram_bot_token", "123:abc")
    monkeypatch.setattr(rota.settings, "telegram_bot_usuario", "@MonitorDeVagasBot")


def test_gerar_codigo_grava_seis_digitos_que_valem_dez_minutos(sessao, criar_usuario):
    ana = criar_usuario()

    gerar_codigo(sessao, ana, AGORA, sortear=lambda: "012345")

    assert ana.telegram_codigo == "012345"
    assert ana.telegram_codigo_expira_em == AGORA + timedelta(minutes=10)


def test_gerar_codigo_sorteia_de_novo_se_o_codigo_estiver_em_uso(sessao, criar_usuario):
    ana, bia = criar_usuario("ana@exemplo.com"), criar_usuario("bia@exemplo.com")
    gerar_codigo(sessao, ana, AGORA, sortear=lambda: "111111")
    sorteios = iter(["111111", "222222"])

    gerar_codigo(sessao, bia, AGORA, sortear=lambda: next(sorteios))

    assert (ana.telegram_codigo, bia.telegram_codigo) == ("111111", "222222")


def test_gerar_codigo_reaproveita_codigo_expirado_de_outra_pessoa(sessao, criar_usuario):
    ana, bia = criar_usuario("ana@exemplo.com"), criar_usuario("bia@exemplo.com")
    gerar_codigo(sessao, ana, AGORA, sortear=lambda: "111111")

    gerar_codigo(sessao, bia, AGORA + timedelta(minutes=11), sortear=lambda: "111111")

    sessao.refresh(ana)
    assert ana.telegram_codigo is None
    assert bia.telegram_codigo == "111111"


def test_gerar_codigo_desiste_depois_de_cinco_colisoes(sessao, criar_usuario):
    ana, bia = criar_usuario("ana@exemplo.com"), criar_usuario("bia@exemplo.com")
    gerar_codigo(sessao, ana, AGORA, sortear=lambda: "111111")

    with pytest.raises(RuntimeError, match="código livre"):
        gerar_codigo(sessao, bia, AGORA, sortear=lambda: "111111")


def test_vincular_grava_o_chat_e_apaga_o_codigo(sessao, criar_usuario):
    ana = criar_usuario()
    gerar_codigo(sessao, ana, AGORA, sortear=lambda: "123456")

    assert vincular(sessao, "123456", 777, AGORA + timedelta(minutes=9)) == RESPOSTA_VINCULADO

    assert ana.telegram_chat_id == 777
    assert ana.telegram_codigo is None
    assert ana.telegram_codigo_expira_em is None


def test_vincular_com_codigo_expirado_ou_inexistente(sessao, criar_usuario):
    ana = criar_usuario()
    gerar_codigo(sessao, ana, AGORA, sortear=lambda: "123456")

    assert vincular(sessao, "123456", 777, AGORA + timedelta(minutes=10)) == RESPOSTA_EXPIRADO
    assert vincular(sessao, "654321", 777, AGORA) == RESPOSTA_INVALIDO
    assert ana.telegram_chat_id is None


def test_chat_que_ja_era_de_outra_conta_passa_para_a_nova(sessao, criar_usuario):
    antiga = criar_usuario("antiga@exemplo.com", telegram_chat_id=777)
    nova = criar_usuario("nova@exemplo.com")
    gerar_codigo(sessao, nova, AGORA, sortear=lambda: "123456")

    assert vincular(sessao, "123456", 777, AGORA) == RESPOSTA_VINCULADO

    sessao.refresh(antiga)
    assert antiga.telegram_chat_id is None
    assert nova.telegram_chat_id == 777


def test_fluxo_do_worker_responde_cada_caso(sessao, criar_usuario):
    ana = criar_usuario()
    gerar_codigo(sessao, ana, AGORA, sortear=lambda: "123456")
    bot = BotFalso("/start 000000", "/start 123456")
    depois = AGORA + timedelta(minutes=1)
    vinculador = Vinculador(bot, lambda: nullcontext(sessao), agora=lambda: depois)

    assert vinculador.rodar_uma_vez() == 2

    assert bot.enviadas == [(777, RESPOSTA_INVALIDO), (777, RESPOSTA_VINCULADO)]
    sessao.refresh(ana)
    assert ana.telegram_chat_id == 777
    assert vinculador.rodar_uma_vez() == 0


def test_cinco_codigos_errados_bloqueiam_o_chat(sessao, criar_usuario):
    ana = criar_usuario()
    gerar_codigo(sessao, ana, AGORA, sortear=lambda: "123456")
    bot = BotFalso(*[f"/start 00000{i}" for i in range(5)], "/start 123456")

    Vinculador(bot, lambda: nullcontext(sessao), agora=lambda: AGORA).rodar_uma_vez()

    assert bot.enviadas[-1] == (777, RESPOSTA_MUITAS_TENTATIVAS)
    sessao.refresh(ana)
    assert ana.telegram_chat_id is None


def test_erro_no_banco_nao_responde_nem_derruba(caplog):
    def fabrica():
        raise RuntimeError("banco fora do ar")

    bot = BotFalso("/start 123456")

    assert Vinculador(bot, fabrica).rodar_uma_vez() == 0
    assert bot.enviadas == []
    assert "erro ao vincular" in caplog.text


def test_rotas_exigem_login(client):
    assert client.post("/telegram/codigo").status_code == 401
    assert client.delete("/telegram").status_code == 401


def test_sem_token_no_servidor_responde_503(api_logada, criar_usuario, monkeypatch):
    monkeypatch.setattr(rota.settings, "telegram_bot_token", "")

    resp = api_logada(criar_usuario()).post("/telegram/codigo")

    assert resp.status_code == 503
    assert resp.json() == {"detail": "O Telegram não está configurado no servidor"}


def test_gerar_codigo_pela_api(api_logada, criar_usuario, com_token, monkeypatch):
    monkeypatch.setattr(vinculo_telegram, "sortear_codigo", lambda: "123456")
    api = api_logada(criar_usuario())

    resp = api.post("/telegram/codigo")

    assert resp.status_code == 200
    corpo = resp.json()
    assert corpo["codigo"] == "123456"
    assert corpo["bot"] == "MonitorDeVagasBot"
    assert corpo["link"] == "https://t.me/MonitorDeVagasBot?start=123456"
    expira = datetime.fromisoformat(corpo["expira_em"])
    assert timedelta(minutes=9) < expira - datetime.now(UTC) <= timedelta(minutes=10)


def test_codigo_sem_usuario_do_bot_vem_sem_link(api_logada, criar_usuario, com_token, monkeypatch):
    monkeypatch.setattr(rota.settings, "telegram_bot_usuario", "")

    corpo = api_logada(criar_usuario()).post("/telegram/codigo").json()

    assert len(corpo["codigo"]) == 6
    assert corpo["bot"] is None
    assert corpo["link"] is None


def test_desconectar_pela_api(api_logada, criar_usuario, sessao):
    ana = criar_usuario(telegram_chat_id=777)
    api = api_logada(ana)
    assert api.get("/auth/eu").json()["telegram_vinculado"] is True

    assert api.delete("/telegram").status_code == 204

    sessao.refresh(ana)
    assert ana.telegram_chat_id is None
    assert api.get("/auth/eu").json()["telegram_vinculado"] is False
