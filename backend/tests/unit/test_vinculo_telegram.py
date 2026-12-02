from datetime import UTC, datetime, timedelta

import pytest

from app.services.vinculo_telegram import (
    RESPOSTA_INVALIDO,
    RESPOSTA_MUITAS_TENTATIVAS,
    RESPOSTA_SEM_CODIGO,
    LimiteDeTentativas,
    Mensagem,
    Vinculador,
    codigo_da_mensagem,
    ler_mensagem,
    sortear_codigo,
)

AGORA = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("texto", "codigo"),
    [
        ("/start 123456", "123456"),
        ("  /start   123456  ", "123456"),
        ("/START 123456", "123456"),
        ("/start@MonitorDeVagasBot 123456", "123456"),
        ("123456", "123456"),
        ("/start 12ab", "12ab"),
        ("/start", None),
        ("/start@MonitorDeVagasBot", None),
        ("oi", None),
        ("/ajuda 123456", None),
        ("1234567", None),
        ("/start 123 456", None),
    ],
)
def test_codigo_da_mensagem(texto, codigo):
    assert codigo_da_mensagem(texto) == codigo


def update(update_id=1, texto="/start 123456", tipo="private", chat_id=42):
    return {
        "update_id": update_id,
        "message": {"chat": {"id": chat_id, "type": tipo}, "text": texto},
    }


def test_ler_mensagem_de_chat_privado():
    assert ler_mensagem(update()) == Mensagem(update_id=1, chat_id=42, texto="/start 123456")


@pytest.mark.parametrize(
    "bruto",
    [
        update(tipo="group"),
        {"update_id": 1},
        {"update_id": 1, "message": {"chat": {"id": 1, "type": "private"}, "sticker": {}}},
        {"update_id": 1, "edited_message": {}},
    ],
)
def test_ler_mensagem_ignora_o_que_nao_e_texto_em_chat_privado(bruto):
    assert ler_mensagem(bruto) is None


def test_sortear_codigo_tem_sempre_seis_digitos():
    codigos = {sortear_codigo() for _ in range(200)}

    assert all(len(c) == 6 and c.isdigit() for c in codigos)
    assert len(codigos) > 150


def test_limite_bloqueia_depois_de_cinco_erros_na_janela():
    limite = LimiteDeTentativas()
    for _ in range(4):
        limite.errou(42, AGORA)
    assert not limite.bloqueado(42, AGORA)

    limite.errou(42, AGORA)
    assert limite.bloqueado(42, AGORA)
    assert not limite.bloqueado(99, AGORA)


def test_limite_libera_quando_a_janela_passa_ou_acerta():
    limite = LimiteDeTentativas(maximo=1)
    limite.errou(42, AGORA)
    assert limite.bloqueado(42, AGORA + timedelta(minutes=9))
    assert not limite.bloqueado(42, AGORA + timedelta(minutes=10))

    limite.errou(42, AGORA)
    limite.acertou(42)
    assert not limite.bloqueado(42, AGORA)


class BotFalso:
    def __init__(self, updates=None, falhar_leitura=False, falhar_envio=False):
        self.updates = updates or []
        self.falhar_leitura = falhar_leitura
        self.falhar_envio = falhar_envio
        self.offsets = []
        self.enviadas = []

    def atualizacoes(self, offset=None):
        self.offsets.append(offset)
        if self.falhar_leitura:
            raise RuntimeError("Telegram respondeu 409: Conflict")
        return self.updates

    def enviar(self, chat_id, texto):
        if self.falhar_envio:
            raise RuntimeError("Telegram respondeu 403: bot bloqueado")
        self.enviadas.append((chat_id, texto))


def sem_banco():
    raise AssertionError("não devia abrir sessão")


def test_mensagem_sem_codigo_recebe_instrucoes_sem_abrir_o_banco():
    bot = BotFalso([update(5, "oi"), update(6, "/start")])
    vinculador = Vinculador(bot, sem_banco, agora=lambda: AGORA)

    assert vinculador.rodar_uma_vez() == 2
    assert bot.enviadas == [(42, RESPOSTA_SEM_CODIGO), (42, RESPOSTA_SEM_CODIGO)]
    assert vinculador.offset == 7


def test_codigo_com_formato_errado_conta_como_tentativa():
    bot = BotFalso([update(i, "/start abc") for i in range(6)])
    vinculador = Vinculador(bot, sem_banco, agora=lambda: AGORA)

    vinculador.rodar_uma_vez()

    assert [t for _, t in bot.enviadas] == [RESPOSTA_INVALIDO] * 5 + [RESPOSTA_MUITAS_TENTATIVAS]


def test_offset_avanca_e_confirma_as_mensagens_lidas():
    bot = BotFalso([update(10, "oi"), {"update_id": 11, "edited_message": {}}])
    vinculador = Vinculador(bot, sem_banco)

    vinculador.rodar_uma_vez()
    vinculador.rodar_uma_vez()

    assert bot.offsets == [None, 12]


def test_falha_ao_ler_nao_derruba_o_worker(caplog):
    vinculador = Vinculador(BotFalso(falhar_leitura=True), sem_banco)

    assert vinculador.rodar_uma_vez() == 0
    assert "409" in caplog.text
    assert vinculador.offset is None


def test_falha_ao_responder_nao_derruba_o_worker(caplog):
    vinculador = Vinculador(BotFalso([update(1, "oi")], falhar_envio=True), sem_banco)

    assert vinculador.rodar_uma_vez() == 0
    assert vinculador.offset == 2
    assert "403" in caplog.text
