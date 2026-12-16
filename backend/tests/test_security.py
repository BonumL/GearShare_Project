import hashlib

import jwt
import pytest
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.core.security import (
    ALGORITHM,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_deux_hashages_du_meme_mot_de_passe_sont_differents() -> None:
    password = "mot-de-passe-de-test"

    assert hash_password(password) != hash_password(password)


def test_verification_accepte_le_bon_mot_de_passe_et_refuse_un_mauvais() -> None:
    stored = hash_password("mot-de-passe-de-test")

    assert verify_password("mot-de-passe-de-test", stored)
    assert not verify_password("autre-mot-de-passe", stored)


def test_verification_refuse_un_condensat_malforme() -> None:
    assert not verify_password("mot-de-passe-de-test", "x")


def test_verification_accepte_un_condensat_avec_un_autre_nombre_iterations() -> None:
    password = "mot-de-passe-de-test"
    iterations = 1
    salt = bytes.fromhex("00112233445566778899aabbccddeeff")
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    stored = f"{ALGORITHM}${iterations}${salt.hex()}${digest.hex()}"

    assert verify_password(password, stored)


def test_creation_jeton_utilise_la_duree_configuree() -> None:
    token = create_access_token(user_id=42)

    payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])

    assert set(payload) == {"sub", "iat", "exp"}
    assert payload["sub"] == "42"


def test_decodage_refuse_un_jeton_sans_expiration() -> None:
    token = jwt.encode(
        {"sub": "42", "iat": 1},
        settings.jwt_secret,
        algorithm="HS256",
    )

    with pytest.raises(jwt.MissingRequiredClaimError):
        decode_access_token(token)


def test_configuration_refuse_un_secret_jwt_trop_court() -> None:
    with pytest.raises(ValidationError):
        Settings(database_url="sqlite://", jwt_secret="secret")
