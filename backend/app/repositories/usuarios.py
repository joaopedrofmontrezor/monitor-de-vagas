from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Usuario


class EmailJaCadastrado(Exception):
    pass


def normalizar_email(email: str) -> str:
    return email.strip().lower()


class UsuarioRepository:
    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def por_id(self, usuario_id: int) -> Usuario | None:
        return self._sessao.get(Usuario, usuario_id)

    def por_email(self, email: str) -> Usuario | None:
        consulta = select(Usuario).where(Usuario.email == normalizar_email(email))
        return self._sessao.scalar(consulta)

    def criar(self, email: str, senha_hash: str) -> Usuario:
        if self.por_email(email) is not None:
            raise EmailJaCadastrado(email)
        usuario = Usuario(email=normalizar_email(email), senha_hash=senha_hash)
        try:
            with self._sessao.begin_nested():
                self._sessao.add(usuario)
        except IntegrityError:
            raise EmailJaCadastrado(email) from None
        return usuario
