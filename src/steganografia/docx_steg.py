"""Esteganografía en documentos DOCX.

El mensaje se añade como un párrafo al final del documento con el formato
``<!--hidden_payload:BASE64-->``. Ojo: el párrafo es **visible** si alguien
abre el documento en Word; no es un campo oculto. Si se pasa ``password``,
el mensaje se cifra antes de guardarlo.
"""

import base64
from typing import Optional

from docx import Document

START_TAG = "<!--hidden_payload:"
END_TAG = "-->"


class DocxSteganography:
    @staticmethod
    def encode(carrier_path: str, out_path: str, payload: str, password: Optional[str] = None) -> None:
        """Guarda en ``out_path`` una copia de ``carrier_path`` con el mensaje añadido."""
        if password:
            from src.utils.crypto import encrypt_message

            payload = encrypt_message(payload, password)

        doc = Document(carrier_path)
        encoded = base64.b64encode(payload.encode("utf-8")).decode("utf-8")
        doc.add_paragraph(f"{START_TAG}{encoded}{END_TAG}")
        doc.save(out_path)

    @staticmethod
    def decode(carrier_path: str, password: Optional[str] = None) -> str:
        """Devuelve el mensaje oculto. Lanza ``ValueError`` si no hay ninguno."""
        doc = Document(carrier_path)
        for para in doc.paragraphs:
            text = para.text
            if START_TAG not in text:
                continue
            start = text.find(START_TAG) + len(START_TAG)
            end = text.find(END_TAG, start)
            if end == -1:
                continue
            decoded = base64.b64decode(text[start:end]).decode("utf-8")
            if password:
                from src.utils.crypto import decrypt_message

                decoded = decrypt_message(decoded, password)
            return decoded
        raise ValueError("No se encontró información oculta en el DOCX.")
