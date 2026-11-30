from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.config import Settings
from app.services.auth import (
    SEGREDO_DE_DESENVOLVIMENTO,
    SegredoInseguro,
    chave_jwt,
    criar_token,
    gerar_hash,
    ler_token,
    senha_confere,
)

AGORA = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)
SEGREDO = "x" * 40


def config(**campos) -> Settings:
    return Settings(_env_file=None, **campos)


def test_hash_nao_guarda_a_senha_e_confere():
    senha_hash = gerar_hash("minha-senha-123")

    assert "minha-senha-123" not in senha_hash
    assert senha_hash.startswith("$argon2id$")
    assert senha_confere(senha_hash, "minha-senha-123")
    assert not senha_confere(senha_hash, "outra-senha-123")


def test_mesma_senha_gera_hashes_diferentes():
    assert gerar_hash("minha-senha-123") != gerar_hash("minha-senha-123")


def test_sem_usuario_ou_hash_quebrado_nunca_confere():
    assert not senha_confere(None, "qualquer-coisa")
    assert not senha_confere(None, "senha-que-ninguem-usa")
    assert not senha_confere("isto-nao-e-hash", "qualquer-coisa")


def test_token_leva_o_id_do_usuario():
    token = criar_token(42, agora=datetime.now(UTC))

    assert ler_token(token) == 42


def test_token_expira_depois_da_duracao_da_sessao():
    cfg = config(sessao_horas=1)
    token = criar_token(42, agora=datetime.now(UTC) - timedelta(hours=2), config=cfg)

    assert ler_token(token, config=cfg) is None


@pytest.mark.parametrize(
    "token",
    [
        "nao-e-jwt",
        jwt.encode({"sub": "42", "exp": AGORA + timedelta(days=9999)}, "outra-chave" * 4),
        jwt.encode({"sub": "42"}, SEGREDO_DE_DESENVOLVIMENTO),
        jwt.encode({"sub": "abc", "exp": AGORA + timedelta(days=9999)}, SEGREDO_DE_DESENVOLVIMENTO),
        jwt.encode(
            {"sub": "42", "exp": AGORA + timedelta(days=9999)},
            SEGREDO_DE_DESENVOLVIMENTO,
            algorithm="HS384",
        ),
    ],
    ids=["lixo", "outra-chave", "sem-exp", "sub-nao-numerico", "outro-algoritmo"],
)
def test_token_invalido_vira_none(token):
    assert ler_token(token) is None


def test_local_sem_segredo_usa_o_de_desenvolvimento():
    assert chave_jwt(config(ambiente="local", jwt_segredo="")) == SEGREDO_DE_DESENVOLVIMENTO


@pytest.mark.parametrize("segredo", ["", "curto"])
def test_fora_do_local_exige_segredo_forte(segredo):
    with pytest.raises(SegredoInseguro, match="32"):
        chave_jwt(config(ambiente="producao", jwt_segredo=segredo))


def test_segredo_configurado_e_usado():
    cfg = config(ambiente="producao", jwt_segredo=SEGREDO)
    token = criar_token(7, agora=datetime.now(UTC), config=cfg)

    assert ler_token(token, config=cfg) == 7
    assert ler_token(token) is None
