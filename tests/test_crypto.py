"""Pruebas del cifrado con contraseña (src/utils/crypto.py)."""

import base64

import pytest

from src.utils import crypto
from src.utils.crypto import decrypt_message, encrypt_message


@pytest.fixture(autouse=True)
def _fast_kdf(monkeypatch):
    """Menos iteraciones solo en las pruebas, para que corran rápido."""
    monkeypatch.setattr(crypto, "ITERATIONS", 1_000)


@pytest.mark.parametrize("algorithm", ["Fernet", "AES"])
def test_roundtrip(algorithm):
    token = encrypt_message("Mensaje secreto", "clave123", algorithm)
    assert decrypt_message(token, "clave123", algorithm) == "Mensaje secreto"


@pytest.mark.parametrize("algorithm", ["Fernet", "AES"])
def test_roundtrip_unicode(algorithm):
    texto = "Contraseña: ñandú 🔐 日本語"
    token = encrypt_message(texto, "clave", algorithm)
    assert decrypt_message(token, "clave", algorithm) == texto


@pytest.mark.parametrize("algorithm", ["Fernet", "AES"])
def test_same_message_gives_different_tokens(algorithm):
    """La sal y el nonce son aleatorios: dos cifrados nunca coinciden."""
    a = encrypt_message("hola", "clave", algorithm)
    b = encrypt_message("hola", "clave", algorithm)
    assert a != b


@pytest.mark.parametrize("algorithm", ["Fernet", "AES"])
def test_wrong_password_is_rejected(algorithm):
    token = encrypt_message("hola", "correcta", algorithm)
    with pytest.raises(ValueError, match="incorrecta"):
        decrypt_message(token, "otra", algorithm)


@pytest.mark.parametrize("algorithm", ["Fernet", "AES"])
def test_tampered_message_is_rejected(algorithm):
    token = encrypt_message("hola", "clave", algorithm)
    blob = bytearray(base64.urlsafe_b64decode(token))
    blob[-1] ^= 0x01  # altera un solo bit del final
    tampered = base64.urlsafe_b64encode(bytes(blob)).decode()
    with pytest.raises(ValueError):
        decrypt_message(tampered, "clave", algorithm)


def test_algorithm_mismatch_is_rejected():
    token = encrypt_message("hola", "clave", "AES")
    with pytest.raises(ValueError, match="AES"):
        decrypt_message(token, "clave", "Fernet")


def test_unsupported_algorithm():
    with pytest.raises(ValueError, match="no soportado"):
        encrypt_message("hola", "clave", "ROT13")
    with pytest.raises(ValueError, match="no soportado"):
        decrypt_message("x", "clave", "ROT13")


def test_empty_password_is_rejected():
    with pytest.raises(ValueError, match="vacía"):
        encrypt_message("hola", "")


@pytest.mark.parametrize("basura", ["", "no-es-base64!!", "QUJD", "ñ"])
def test_garbage_input_is_rejected(basura):
    with pytest.raises(ValueError):
        decrypt_message(basura, "clave")
