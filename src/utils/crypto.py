"""Cifrado de mensajes con contraseña.

Formato del texto cifrado (todo codificado en base64 *url-safe*)::

    "STG" | version (1 byte) | algoritmo (1 byte) | sal (16 bytes) | carga

- La clave se deriva de la contraseña con PBKDF2-HMAC-SHA512 y una sal
  aleatoria distinta para cada mensaje.
- ``Fernet``: AES-128-CBC + HMAC-SHA256 (la carga es el token de Fernet).
- ``AES``: AES-256-GCM (la carga es ``nonce (12 bytes) | texto cifrado``).
  GCM autentica el mensaje: si alguien lo altera, el descifrado falla.

Si la contraseña es incorrecta o los datos fueron alterados se lanza
``ValueError``; nunca se devuelve basura silenciosamente.
"""

from __future__ import annotations

import base64
import binascii
import os

from cryptography.exceptions import InvalidTag
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

MAGIC = b"STG"
VERSION = 1
SALT_SIZE = 16
NONCE_SIZE = 12
# Recomendación de OWASP (2023) para PBKDF2-HMAC-SHA512.
ITERATIONS = 210_000

ALGORITHMS = {"Fernet": 1, "AES": 2}
_ALGORITHM_NAMES = {code: name for name, code in ALGORITHMS.items()}
_HEADER_SIZE = len(MAGIC) + 2 + SALT_SIZE
_ERROR_PASSWORD = "Contraseña incorrecta o datos alterados."


def _derive_key(password: str, salt: bytes) -> bytes:
    """Deriva una clave de 32 bytes a partir de la contraseña y la sal."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA512(),
        length=32,
        salt=salt,
        iterations=ITERATIONS,
    )
    return kdf.derive(password.encode("utf-8"))


def _check_algorithm(algorithm: str) -> int:
    if algorithm not in ALGORITHMS:
        raise ValueError(f"Algoritmo no soportado: {algorithm!r}. Usa 'Fernet' o 'AES'.")
    return ALGORITHMS[algorithm]


def encrypt_message(message: str, password: str, algorithm: str = "Fernet") -> str:
    """Cifra ``message`` con ``password`` y devuelve texto listo para ocultar."""
    code = _check_algorithm(algorithm)
    if not password:
        raise ValueError("La contraseña no puede estar vacía.")

    salt = os.urandom(SALT_SIZE)
    key = _derive_key(password, salt)
    data = message.encode("utf-8")

    if algorithm == "Fernet":
        payload = Fernet(base64.urlsafe_b64encode(key)).encrypt(data)
    else:
        nonce = os.urandom(NONCE_SIZE)
        payload = nonce + AESGCM(key).encrypt(nonce, data, None)

    blob = MAGIC + bytes([VERSION, code]) + salt + payload
    return base64.urlsafe_b64encode(blob).decode("ascii")


def decrypt_message(token: str, password: str, algorithm: str = "Fernet") -> str:
    """Descifra un texto generado por :func:`encrypt_message`.

    ``algorithm`` debe coincidir con el usado al cifrar.
    """
    expected = _check_algorithm(algorithm)

    try:
        blob = base64.urlsafe_b64decode(token.encode("ascii"))
    except (binascii.Error, UnicodeEncodeError) as exc:
        raise ValueError("El texto cifrado no tiene un formato válido.") from exc

    if len(blob) <= _HEADER_SIZE or not blob.startswith(MAGIC):
        raise ValueError("El texto cifrado no tiene un formato válido.")

    version, code = blob[len(MAGIC)], blob[len(MAGIC) + 1]
    if version != VERSION:
        raise ValueError(f"Versión de formato no soportada: {version}.")
    if code != expected:
        used = _ALGORITHM_NAMES.get(code, "desconocido")
        raise ValueError(f"El mensaje se cifró con {used}, no con {algorithm}.")

    salt = blob[len(MAGIC) + 2 : _HEADER_SIZE]
    payload = blob[_HEADER_SIZE:]
    key = _derive_key(password, salt)

    try:
        if algorithm == "Fernet":
            data = Fernet(base64.urlsafe_b64encode(key)).decrypt(payload)
        else:
            if len(payload) <= NONCE_SIZE:
                raise ValueError("El texto cifrado no tiene un formato válido.")
            data = AESGCM(key).decrypt(payload[:NONCE_SIZE], payload[NONCE_SIZE:], None)
    except (InvalidToken, InvalidTag) as exc:
        raise ValueError(_ERROR_PASSWORD) from exc

    return data.decode("utf-8")
