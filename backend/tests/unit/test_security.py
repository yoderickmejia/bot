"""Tests de seguridad: hashing de contraseñas y JWT."""
import pytest
from datetime import timedelta

from jose import JWTError

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


class TestPasswordHashing:
    def test_hash_y_verify_password_correcta(self):
        password = "mi_password_seguro_123"
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True

    def test_password_incorrecta_falla(self):
        hashed = hash_password("password_correcto")
        assert verify_password("password_incorrecto", hashed) is False

    def test_string_vacio_no_hace_match_con_hash(self):
        hashed = hash_password("alguna_password")
        assert verify_password("", hashed) is False

    def test_bcrypt_genera_salt_diferente_cada_vez(self):
        """Dos hashes del mismo password deben ser distintos (salt aleatorio)."""
        password = "misma_password"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        assert hash1 != hash2
        # Pero ambos verifican correctamente
        assert verify_password(password, hash1) is True
        assert verify_password(password, hash2) is True


class TestJWT:
    def test_crear_y_decodificar_token(self):
        data = {"sub": "admin@test.com", "rol": "admin"}
        token = create_access_token(data)
        payload = decode_access_token(token)
        assert payload["sub"] == "admin@test.com"
        assert payload["rol"] == "admin"

    def test_token_contiene_exp(self):
        """El token debe incluir campo 'exp' de expiración."""
        token = create_access_token({"sub": "test@test.com"})
        payload = decode_access_token(token)
        assert "exp" in payload

    def test_token_expirado_lanza_jwterror(self):
        token = create_access_token(
            {"sub": "test@test.com"},
            expires_delta=timedelta(seconds=-1),
        )
        with pytest.raises(JWTError):
            decode_access_token(token)

    def test_token_firma_invalida_lanza_jwterror(self):
        token = create_access_token({"sub": "test@test.com"})
        partes = token.split(".")
        token_adulterado = partes[0] + "." + partes[1] + ".firma_completamente_falsa"
        with pytest.raises(JWTError):
            decode_access_token(token_adulterado)

    def test_token_malformado_lanza_jwterror(self):
        with pytest.raises(JWTError):
            decode_access_token("esto.no.es.un.jwt.valido")

    def test_token_viewer_preserva_rol(self):
        token = create_access_token({"sub": "viewer@test.com", "rol": "viewer"})
        payload = decode_access_token(token)
        assert payload["rol"] == "viewer"

    def test_expires_delta_personalizado(self):
        """Un token con expires_delta=1h debe decodificarse correctamente."""
        token = create_access_token(
            {"sub": "test@test.com"},
            expires_delta=timedelta(hours=1),
        )
        payload = decode_access_token(token)
        assert payload["sub"] == "test@test.com"
