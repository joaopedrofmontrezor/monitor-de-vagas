from datetime import UTC, date, datetime, timedelta

import pytest

from app.models import AlertaEnviado, ExecucaoColeta, Vaga
from app.repositories.estatisticas import DIAS, EstatisticasRepository
from app.services.deduplicacao import chave_conteudo, url_canonica

pytestmark = pytest.mark.integracao

HOJE = date(2026, 12, 8)


def nova_vaga(sessao, n: int, titulo: str, coletada_em: datetime, **campos) -> Vaga:
    url = f"https://x.com/vagas/{n}"
    vaga = Vaga(
        fonte=campos.pop("fonte", "greenhouse"),
        titulo=titulo,
        empresa="Acme",
        cidade="São Paulo - SP",
        url=url,
        url_canonica=url_canonica(url),
        chave_conteudo=chave_conteudo(f"{titulo} {n}", "Acme", "São Paulo - SP"),
        coletada_em=coletada_em,
        **campos,
    )
    sessao.add(vaga)
    sessao.flush()
    return vaga


def utc(dia: int, hora: int) -> datetime:
    return datetime(2026, 12, dia, hora, 0, tzinfo=UTC)


def test_banco_vazio_devolve_zeros_e_30_dias(sessao):
    stats = EstatisticasRepository(sessao).calcular(hoje=HOJE)

    assert (stats.total_vagas, stats.total_alertas, stats.total_usuarios) == (0, 0, 0)
    assert stats.ultima_coleta is None
    assert len(stats.vagas_por_dia) == DIAS
    assert stats.vagas_por_dia[0].dia == HOJE - timedelta(days=DIAS - 1)
    assert stats.vagas_por_dia[-1].dia == HOJE
    assert all(d.total == 0 for d in stats.vagas_por_dia)
    assert stats.vagas_por_fonte == stats.vagas_por_tipo == stats.vagas_por_area == []


def test_numeros_conferem_com_os_dados_semeados(sessao, criar_usuario):
    ana = criar_usuario("ana@exemplo.com")
    criar_usuario("bia@exemplo.com")
    v1 = nova_vaga(sessao, 1, "Estágio em Dados", utc(8, 12))
    nova_vaga(sessao, 2, "Estágio em Marketing", utc(8, 2))
    nova_vaga(sessao, 3, "Desenvolvedor Júnior", utc(7, 15), fonte="github", tipo="junior")
    nova_vaga(sessao, 4, "Estágio em Biologia", utc(1, 15) - timedelta(days=40))
    sessao.add(AlertaEnviado(usuario_id=ana.id, vaga_id=v1.id))
    sessao.add_all(
        [
            ExecucaoColeta(coletor="greenhouse", inicio=utc(8, 11), fim=utc(8, 12)),
            ExecucaoColeta(coletor="github", inicio=utc(8, 13), fim=None),
        ]
    )
    sessao.flush()

    stats = EstatisticasRepository(sessao).calcular(hoje=HOJE)

    assert (stats.total_vagas, stats.total_alertas, stats.total_usuarios) == (4, 1, 2)
    assert stats.ultima_coleta == utc(8, 12)
    por_dia = {d.dia: d.total for d in stats.vagas_por_dia if d.total}
    assert por_dia == {date(2026, 12, 8): 1, date(2026, 12, 7): 2}
    assert [(g.nome, g.total) for g in stats.vagas_por_fonte] == [("greenhouse", 3), ("github", 1)]
    assert [(g.nome, g.total) for g in stats.vagas_por_tipo] == [("estagio", 3), ("junior", 1)]
    assert [(g.nome, g.total) for g in stats.vagas_por_area] == [
        ("Dados", 1),
        ("Desenvolvimento", 1),
        ("Negócios", 1),
        ("Outras", 1),
    ]


def test_rota_usa_o_banco(client, sessao, sobrescrever_db):
    nova_vaga(sessao, 1, "Estágio em Dados", datetime.now(UTC))
    sobrescrever_db(sessao)

    corpo = client.get("/stats").json()

    assert corpo["total_vagas"] == 1
    assert corpo["vagas_por_dia"][-1]["total"] == 1
