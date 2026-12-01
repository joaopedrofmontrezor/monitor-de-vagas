from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select

from app.coletores.base import VagaColetada
from app.coletores.registry import RegistroColetores
from app.models import AlertaEnviado, Perfil
from app.services.alertas import ResumoAlertas, alertar, registrar_alertas
from app.services.pipeline import ResultadoColeta, executar_coletor
from app.worker import coletar

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 8, 15, 0, tzinfo=UTC)


class Telegram:
    def __init__(self, falhar_para: set[int] | None = None) -> None:
        self.enviadas: list[tuple[int, str]] = []
        self.falhar_para = falhar_para or set()

    def __call__(self, chat_id: int, texto: str) -> None:
        if chat_id in self.falhar_para:
            raise RuntimeError("Telegram respondeu 403: bot bloqueado")
        self.enviadas.append((chat_id, texto))


class ColetorFalso:
    nome = "falso"
    intervalo_horas = 6

    def __init__(self, vagas: list[VagaColetada]) -> None:
        self.vagas = vagas

    def coletar(self) -> list[VagaColetada]:
        return list(self.vagas)


def coletada(n: int, titulo: str = "Estágio em Python", **campos) -> VagaColetada:
    return VagaColetada(
        fonte="falso",
        url=f"https://exemplo.com/vagas/{n}",
        titulo=titulo,
        empresa="Acme",
        cidade="São Paulo, SP",
        **campos,
    )


@pytest.fixture
def com_perfil(sessao, criar_usuario):
    def _criar(email="ana@exemplo.com", chat_id=111, **campos):
        usuario = criar_usuario(email, telegram_chat_id=chat_id)
        dados = {"palavras_chave": ["python"], "cidade": "São Paulo - SP"} | campos
        sessao.add(Perfil(usuario_id=usuario.id, **dados))
        sessao.flush()
        return usuario

    return _criar


def gravar_vagas(sessao, *vagas: VagaColetada) -> list[int]:
    return executar_coletor(ColetorFalso(list(vagas)), sessao).ids_novos


def alertas(sessao) -> list[AlertaEnviado]:
    return list(sessao.scalars(select(AlertaEnviado).order_by(AlertaEnviado.id)))


def test_vaga_compativel_gera_alerta_e_vai_para_o_telegram(sessao, com_perfil):
    ana = com_perfil()
    ids = gravar_vagas(sessao, coletada(1), coletada(2, titulo="Estágio em Marketing"))
    telegram = Telegram()

    resumo = registrar_alertas(sessao, ids, telegram, agora=lambda: AGORA)

    assert resumo == ResumoAlertas(
        vagas=2, perfis=1, alertas_novos=1, enviados_telegram=1, falhas_telegram=0
    )
    (alerta,) = alertas(sessao)
    assert (alerta.usuario_id, alerta.vaga_id) == (ana.id, ids[0])
    assert alerta.telegram_enviado_em == AGORA
    assert telegram.enviadas[0][0] == 111
    assert "<b>Estágio em Python</b>" in telegram.enviadas[0][1]


def test_mesmas_vagas_duas_vezes_nao_repetem_o_alerta(sessao, com_perfil):
    com_perfil()
    ids = gravar_vagas(sessao, coletada(1))
    telegram = Telegram()

    primeira = registrar_alertas(sessao, ids, telegram)
    segunda = registrar_alertas(sessao, ids, telegram)

    assert primeira.alertas_novos == 1
    assert segunda.alertas_novos == 0
    assert len(telegram.enviadas) == 1
    assert len(alertas(sessao)) == 1


def test_rodar_o_pipeline_duas_vezes_nao_envia_de_novo(sessao, com_perfil):
    com_perfil()
    coletor = ColetorFalso([coletada(1)])
    telegram = Telegram()

    for _ in range(2):
        resultado = executar_coletor(coletor, sessao)
        alertar([resultado], lambda: sessao, telegram)

    assert len(telegram.enviadas) == 1
    assert len(alertas(sessao)) == 1


def test_queda_durante_o_envio_nao_repete_o_alerta(sessao, com_perfil):
    com_perfil()
    ids = gravar_vagas(sessao, coletada(1))
    telegram = Telegram()

    def enviar_e_cair(chat_id: int, texto: str) -> None:
        telegram(chat_id, texto)
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        registrar_alertas(sessao, ids, enviar_e_cair)
    sessao.rollback()

    assert registrar_alertas(sessao, ids, telegram).alertas_novos == 0
    assert len(telegram.enviadas) == 1
    assert len(alertas(sessao)) == 1


def test_sem_telegram_vinculado_o_alerta_fica_gravado(sessao, com_perfil):
    com_perfil(chat_id=None)
    ids = gravar_vagas(sessao, coletada(1))
    telegram = Telegram()

    resumo = registrar_alertas(sessao, ids, telegram)

    assert resumo.alertas_novos == 1 and resumo.enviados_telegram == 0
    assert telegram.enviadas == []
    assert alertas(sessao)[0].telegram_enviado_em is None


def test_sem_token_do_bot_so_grava(sessao, com_perfil):
    com_perfil()

    resumo = registrar_alertas(sessao, gravar_vagas(sessao, coletada(1)), enviar=None)

    assert resumo.alertas_novos == 1 and resumo.enviados_telegram == 0


def test_falha_no_telegram_conta_e_nao_para_os_outros(sessao, com_perfil):
    com_perfil("ana@exemplo.com", chat_id=111)
    com_perfil("bia@exemplo.com", chat_id=222)
    telegram = Telegram(falhar_para={111})

    resumo = registrar_alertas(sessao, gravar_vagas(sessao, coletada(1)), telegram)

    assert resumo.alertas_novos == 2
    assert resumo.enviados_telegram == 1 and resumo.falhas_telegram == 1
    assert [chat for chat, _ in telegram.enviadas] == [222]
    enviados = [a.telegram_enviado_em is not None for a in alertas(sessao)]
    assert sorted(enviados) == [False, True]


@pytest.mark.parametrize(
    "perfil", [{"ativo": False}, {"palavras_chave": []}], ids=["inativo", "sem-palavras"]
)
def test_perfil_inativo_ou_sem_palavras_nao_recebe(sessao, com_perfil, perfil):
    com_perfil(**perfil)

    resumo = registrar_alertas(sessao, gravar_vagas(sessao, coletada(1)), Telegram())

    assert resumo.perfis == 0 and resumo.alertas_novos == 0


def test_cada_usuario_recebe_so_o_que_combina_com_ele(sessao, com_perfil):
    ana = com_perfil("ana@exemplo.com", chat_id=111)
    bia = com_perfil("bia@exemplo.com", chat_id=222, palavras_chave=["marketing"])
    ids = gravar_vagas(sessao, coletada(1), coletada(2, titulo="Estágio em Marketing"))

    registrar_alertas(sessao, ids, Telegram())

    pares = {(a.usuario_id, a.vaga_id) for a in alertas(sessao)}
    assert pares == {(ana.id, ids[0]), (bia.id, ids[1])}


def test_sem_vagas_novas_nem_abre_sessao():
    def fabrica():
        raise AssertionError("não devia abrir sessão")

    assert alertar([ResultadoColeta(coletor="x")], fabrica) == ResumoAlertas()


def test_erro_nos_alertas_nao_derruba_o_worker(caplog):
    def fabrica():
        raise RuntimeError("banco fora")

    resumo = alertar([ResultadoColeta(coletor="x", ids_novos=[1, 2])], fabrica)

    assert resumo == ResumoAlertas(vagas=2)
    assert "não deu para gerar os alertas de 2 vagas novas" in caplog.text


def test_make_coletar_mostra_os_alertas(sessao, com_perfil, capsys):
    com_perfil(chat_id=None)
    registro = RegistroColetores()
    registro.registrar(ColetorFalso([coletada(1)]))

    codigo = coletar.main([], registro=registro, fabrica_sessao=lambda: sessao)

    assert codigo == 0
    assert "alertas: 1 novos, 0 no Telegram" in capsys.readouterr().out
    assert sessao.scalar(select(func.count()).select_from(AlertaEnviado)) == 1
