from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import UsuarioAtual, get_db
from app.models import Perfil
from app.repositories.perfis import PerfilRepository
from app.schemas.perfil import PERFIL_PADRAO, PerfilEntrada, PerfilSaida

router = APIRouter(prefix="/perfil", tags=["perfil"])

Banco = Annotated[Session, Depends(get_db)]
RESPOSTAS = {401: {"description": "Sem sessão ou sessão expirada"}}


def _saida(perfil: Perfil) -> PerfilSaida:
    return PerfilSaida(
        area=perfil.area,
        palavras_chave=list(perfil.palavras_chave),
        cidade=perfil.cidade,
        aceita_remoto=perfil.aceita_remoto,
        tipo=perfil.tipo,
        ativo=perfil.ativo,
        configurado=True,
        atualizado_em=perfil.atualizado_em,
    )


@router.get("", summary="Perfil de busca de quem está logado", responses=RESPOSTAS)
def ler_perfil(usuario: UsuarioAtual, db: Banco) -> PerfilSaida:
    perfil = PerfilRepository(db).obter(usuario.id)
    return PERFIL_PADRAO if perfil is None else _saida(perfil)


@router.put(
    "",
    summary="Cria ou atualiza o perfil de quem está logado",
    description=(
        "Até 10 palavras-chave de até 40 caracteres; repetidas (ignorando maiúsculas e "
        'acentos) são removidas. A cidade é normalizada ("sp" vira "São Paulo - SP"). '
        "Sem palavra-chave o perfil é salvo, mas não recebe alertas."
    ),
    responses=RESPOSTAS,
)
def salvar_perfil(dados: PerfilEntrada, usuario: UsuarioAtual, db: Banco) -> PerfilSaida:
    perfil = PerfilRepository(db).salvar(usuario.id, dados)
    db.commit()
    return _saida(perfil)
