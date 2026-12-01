from datetime import date

from app.api.deps import get_estatisticas_repository
from app.main import app
from app.schemas.estatisticas import Estatisticas, TotalPorDia, TotalPorGrupo


class RepositorioFalso:
    def calcular(self) -> Estatisticas:
        return Estatisticas(
            total_vagas=3,
            total_alertas=2,
            total_usuarios=1,
            ultima_coleta=None,
            vagas_por_dia=[TotalPorDia(dia=date(2026, 12, 7), total=3)],
            vagas_por_fonte=[TotalPorGrupo(nome="greenhouse", total=3)],
            vagas_por_tipo=[TotalPorGrupo(nome="estagio", total=3)],
            vagas_por_area=[TotalPorGrupo(nome="Dados", total=3)],
        )


def test_stats_devolve_o_que_o_repositorio_calcula(client):
    app.dependency_overrides[get_estatisticas_repository] = RepositorioFalso

    resp = client.get("/stats")

    assert resp.status_code == 200
    assert resp.json() == {
        "total_vagas": 3,
        "total_alertas": 2,
        "total_usuarios": 1,
        "ultima_coleta": None,
        "vagas_por_dia": [{"dia": "2026-12-07", "total": 3}],
        "vagas_por_fonte": [{"nome": "greenhouse", "total": 3}],
        "vagas_por_tipo": [{"nome": "estagio", "total": 3}],
        "vagas_por_area": [{"nome": "Dados", "total": 3}],
    }


def test_stats_nao_pede_login(client):
    app.dependency_overrides[get_estatisticas_repository] = RepositorioFalso

    assert client.get("/stats").status_code == 200
