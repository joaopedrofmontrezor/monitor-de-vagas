from collections import Counter
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import Date, cast, func, select
from sqlalchemy.orm import Session

from app.models import AlertaEnviado, ExecucaoColeta, Usuario, Vaga
from app.schemas.estatisticas import Estatisticas, TotalPorDia, TotalPorGrupo
from app.services.areas import area_da_vaga

FUSO = "America/Sao_Paulo"
DIAS = 30


def hoje_em_sao_paulo() -> date:
    return datetime.now(ZoneInfo(FUSO)).date()


class EstatisticasRepository:
    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def calcular(self, hoje: date | None = None) -> Estatisticas:
        return Estatisticas(
            total_vagas=self._contar(Vaga),
            total_alertas=self._contar(AlertaEnviado),
            total_usuarios=self._contar(Usuario),
            ultima_coleta=self._sessao.scalar(select(func.max(ExecucaoColeta.fim))),
            vagas_por_dia=self._por_dia(hoje or hoje_em_sao_paulo()),
            vagas_por_fonte=self._agrupar(Vaga.fonte),
            vagas_por_tipo=self._agrupar(Vaga.tipo),
            vagas_por_area=self._por_area(),
        )

    def _contar(self, modelo) -> int:
        return self._sessao.scalar(select(func.count()).select_from(modelo)) or 0

    def _por_dia(self, hoje: date) -> list[TotalPorDia]:
        primeiro = hoje - timedelta(days=DIAS - 1)
        inicio = datetime.combine(primeiro, time.min, tzinfo=ZoneInfo(FUSO))
        dia = cast(func.timezone(FUSO, Vaga.coletada_em), Date).label("dia")
        consulta = select(dia, func.count()).where(Vaga.coletada_em >= inicio).group_by(dia)
        totais = {linha.dia: linha[1] for linha in self._sessao.execute(consulta)}
        return [
            TotalPorDia(dia=d, total=totais.get(d, 0))
            for d in (primeiro + timedelta(days=i) for i in range(DIAS))
        ]

    def _agrupar(self, coluna) -> list[TotalPorGrupo]:
        total = func.count().label("total")
        consulta = select(coluna, total).group_by(coluna).order_by(total.desc(), coluna)
        return [TotalPorGrupo(nome=nome, total=n) for nome, n in self._sessao.execute(consulta)]

    def _por_area(self) -> list[TotalPorGrupo]:
        contagem = Counter(area_da_vaga(t) for t in self._sessao.scalars(select(Vaga.titulo)))
        ordem = sorted(contagem.items(), key=lambda item: (-item[1], item[0]))
        return [TotalPorGrupo(nome=nome, total=n) for nome, n in ordem]
