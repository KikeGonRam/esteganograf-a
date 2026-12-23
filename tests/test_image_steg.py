"""Pruebas de esteganografía LSB en imágenes."""

import base64
import secrets

import numpy as np
import pytest
from PIL import Image

from src.steganografia.image import ImageSteganography
from src.utils import crypto


# Contraseñas de prueba generadas al vuelo: así no hay ninguna escrita en el código.
clave_ok = secrets.token_urlsafe(12)
clave_mala = secrets.token_urlsafe(12)


@pytest.fixture(autouse=True)
def _fast_kdf(monkeypatch):
    monkeypatch.setattr(crypto, "ITERATIONS", 1_000)


@pytest.fixture
def white_png(tmp_path):
    path = tmp_path / "portadora.png"
    Image.new("RGB", (100, 100), color="white").save(path)
    return path


def test_text_roundtrip(white_png, tmp_path):
    out = tmp_path / "oculta.png"
    ImageSteganography.encode(str(white_png), str(out), "Mensaje secreto de prueba")
    assert ImageSteganography.decode(str(out)) == "Mensaje secreto de prueba"


def test_text_roundtrip_with_password(white_png, tmp_path):
    out = tmp_path / "oculta.png"
    ImageSteganography.encode(str(white_png), str(out), "solo para ti", password=clave_ok)
    assert ImageSteganography.decode(str(out), password=clave_ok) == "solo para ti"


def test_wrong_password_fails(white_png, tmp_path):
    out = tmp_path / "oculta.png"
    ImageSteganography.encode(str(white_png), str(out), "solo para ti", password=clave_ok)
    with pytest.raises(ValueError):
        ImageSteganography.decode(str(out), password=clave_mala)


@pytest.mark.parametrize("algorithm", ["Fernet", "AES"])
def test_gui_layers_roundtrip(white_png, tmp_path, algorithm):
    """Reproduce lo que hace la interfaz: cifra con el algoritmo elegido y la portadora cifra otra vez."""
    interno = crypto.encrypt_message("archivo.txt||QUJD", "clave", algorithm)
    out = tmp_path / "oculta.png"
    ImageSteganography.encode(str(white_png), str(out), interno, password=clave_ok)

    capa_externa = ImageSteganography.decode(str(out), password=clave_ok)
    assert crypto.decrypt_message(capa_externa, "clave", algorithm) == "archivo.txt||QUJD"


def test_binary_roundtrip(white_png, tmp_path):
    contenido = bytes(range(256))
    secreto_b64 = base64.b64encode(contenido).decode()
    out = tmp_path / "oculta.png"
    ImageSteganography.encode(str(white_png), str(out), secreto_b64, is_binary=True)
    recuperado = ImageSteganography.decode(str(out), is_binary=True)
    assert base64.b64decode(recuperado) == contenido


def test_only_the_least_significant_bit_changes(white_png, tmp_path):
    out = tmp_path / "oculta.png"
    ImageSteganography.encode(str(white_png), str(out), "cambios mínimos")
    original = np.array(Image.open(white_png).convert("RGB"), dtype=int)
    modificada = np.array(Image.open(out).convert("RGB"), dtype=int)
    assert np.abs(original - modificada).max() <= 1


def test_message_too_large_for_image(tmp_path):
    path = tmp_path / "pequena.png"
    Image.new("RGB", (4, 4), color="white").save(path)
    with pytest.raises(ValueError, match="demasiado grande"):
        ImageSteganography.encode(str(path), str(tmp_path / "out.png"), "x" * 500)


def test_image_without_hidden_message(white_png):
    with pytest.raises(ValueError, match="No se encontró"):
        ImageSteganography.decode(str(white_png))
