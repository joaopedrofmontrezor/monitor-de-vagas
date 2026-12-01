from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Perfil
from app.schemas.perfil import PerfilEntrada


class PerfilRepository:
    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def obter(self, usuario_id: int) -> Perfil | None:
        return self._sessao.scalar(select(Perfil).where(Perfil.usuario_id == usuario_id))

    def salvar(self, usuario_id: int, dados: PerfilEntrada) -> Perfil:
        perfil = self.obter(usuario_id)
        if perfil is None:
            perfil = Perfil(usuario_id=usuario_id)
            self._sessao.add(perfil)
        for campo, valor in dados.model_dump().items():
            setattr(perfil, campo, valor)
        self._sessao.flush()
        self._sessao.refresh(perfil)
        return perfil
