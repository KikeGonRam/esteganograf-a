"""Pruebas de las demás portadoras: WAV, PDF, ZIP y DOCX.

MP3 no se prueba aquí porque necesita ffmpeg instalado en el sistema.
"""

import math
import secrets
import struct
import wave
import zipfile

import pytest
from docx import Document
from pypdf import PdfWriter

from src.steganografia.audio import AudioSteganography
from src.steganografia.docx_steg import DocxSteganography
from src.steganografia.pdf import PDFSteganography
from src.steganografia.zip import ZipSteganography
from src.utils import crypto


# Contraseñas de prueba generadas al vuelo: así no hay ninguna escrita en el código.
clave_ok = secrets.token_urlsafe(12)
clave_mala = secrets.token_urlsafe(12)


@pytest.fixture(autouse=True)
def _fast_kdf(monkeypatch):
    monkeypatch.setattr(crypto, "ITERATIONS", 1_000)


# ---------- portadoras sintéticas ----------

@pytest.fixture
def wav_file(tmp_path):
    path = tmp_path / "tono.wav"
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        muestras = (int(12000 * math.sin(2 * math.pi * 440 * n / 8000)) for n in range(8000))
        w.writeframes(b"".join(struct.pack("<h", m) for m in muestras))
    return path


@pytest.fixture
def pdf_file(tmp_path):
    path = tmp_path / "doc.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    with open(path, "wb") as f:
        writer.write(f)
    return path


@pytest.fixture
def zip_file(tmp_path):
    path = tmp_path / "datos.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("nota.txt", "contenido normal")
    return path


@pytest.fixture
def docx_file(tmp_path):
    path = tmp_path / "doc.docx"
    doc = Document()
    doc.add_paragraph("Documento de ejemplo")
    doc.save(path)
    return path


# ---------- WAV ----------

def test_wav_roundtrip(wav_file, tmp_path):
    out = tmp_path / "oculto.wav"
    AudioSteganography.encode_wav(str(wav_file), str(out), "mensaje en audio")
    assert AudioSteganography.decode_wav(str(out)) == "mensaje en audio"


def test_wav_roundtrip_with_password(wav_file, tmp_path):
    out = tmp_path / "oculto.wav"
    AudioSteganography.encode_wav(str(wav_file), str(out), "audio cifrado", password=clave_ok)
    assert AudioSteganography.decode_wav(str(out), password=clave_ok) == "audio cifrado"
    with pytest.raises(ValueError):
        AudioSteganography.decode_wav(str(out), password=clave_mala)


def test_wav_message_too_large(wav_file, tmp_path):
    with pytest.raises(ValueError, match="demasiado grande"):
        AudioSteganography.encode_wav(str(wav_file), str(tmp_path / "o.wav"), "x" * 5000)


# ---------- PDF ----------

def test_pdf_roundtrip(pdf_file, tmp_path):
    out = tmp_path / "oculto.pdf"
    PDFSteganography.encode(str(pdf_file), str(out), "mensaje en pdf")
    assert PDFSteganography.decode(str(out)) == "mensaje en pdf"


def test_pdf_roundtrip_with_password(pdf_file, tmp_path):
    out = tmp_path / "oculto.pdf"
    PDFSteganography.encode(str(pdf_file), str(out), "pdf cifrado", password=clave_ok)
    assert PDFSteganography.decode(str(out), password=clave_ok) == "pdf cifrado"


def test_pdf_without_hidden_message(pdf_file):
    with pytest.raises(ValueError, match="No se encontró"):
        PDFSteganography.decode(str(pdf_file))


# ---------- ZIP ----------

def test_zip_roundtrip_keeps_original_files(zip_file, tmp_path):
    out = tmp_path / "oculto.zip"
    ZipSteganography.encode(str(zip_file), str(out), "mensaje en zip")
    assert ZipSteganography.decode(str(out)) == "mensaje en zip"
    with zipfile.ZipFile(out) as z:
        assert z.read("nota.txt") == b"contenido normal"


def test_zip_password_is_applied(zip_file, tmp_path):
    out = tmp_path / "oculto.zip"
    ZipSteganography.encode(str(zip_file), str(out), "zip cifrado", password=clave_ok)
    # Sin contraseña no se ve el texto original.
    assert "zip cifrado" not in ZipSteganography.decode(str(out))
    assert ZipSteganography.decode(str(out), password=clave_ok) == "zip cifrado"
    with pytest.raises(ValueError):
        ZipSteganography.decode(str(out), password=clave_mala)


def test_zip_without_hidden_message(zip_file):
    with pytest.raises(ValueError, match="No se encontró"):
        ZipSteganography.decode(str(zip_file))


# ---------- DOCX ----------

def test_docx_roundtrip(docx_file, tmp_path):
    out = tmp_path / "oculto.docx"
    DocxSteganography.encode(str(docx_file), str(out), "mensaje en docx")
    assert DocxSteganography.decode(str(out)) == "mensaje en docx"


def test_docx_password_is_applied(docx_file, tmp_path):
    out = tmp_path / "oculto.docx"
    DocxSteganography.encode(str(docx_file), str(out), "docx cifrado", password=clave_ok)
    assert "docx cifrado" not in DocxSteganography.decode(str(out))
    assert DocxSteganography.decode(str(out), password=clave_ok) == "docx cifrado"


def test_docx_without_hidden_message(docx_file):
    with pytest.raises(ValueError, match="No se encontró"):
        DocxSteganography.decode(str(docx_file))
