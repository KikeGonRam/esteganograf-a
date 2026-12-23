"""Esteganografía en archivos ZIP.

El mensaje se guarda como una entrada extra llamada ``.hidden_payload`` dentro
del ZIP. Los demás archivos se copian sin cambios, así que el ZIP resultante
se abre con normalidad. Es ocultación, no cifrado: si se pasa ``password``,
el mensaje se cifra antes de guardarlo.
"""

import base64
import zipfile
from typing import Optional

PAYLOAD_NAME = ".hidden_payload"


class ZipSteganography:
    @staticmethod
    def encode(carrier_path: str, out_path: str, payload: str, password: Optional[str] = None) -> None:
        """Copia ``carrier_path`` a ``out_path`` añadiendo el mensaje oculto."""
        if password:
            from src.utils.crypto import encrypt_message

            payload = encrypt_message(payload, password)

        with zipfile.ZipFile(carrier_path, "r") as zin:
            with zipfile.ZipFile(out_path, "w") as zout:
                for item in zin.infolist():
                    if item.filename == PAYLOAD_NAME:
                        continue  # evita duplicar el mensaje si la portadora ya tenía uno
                    zout.writestr(item, zin.read(item.filename))
                zout.writestr(PAYLOAD_NAME, base64.b64encode(payload.encode("utf-8")))

    @staticmethod
    def decode(carrier_path: str, password: Optional[str] = None) -> str:
        """Devuelve el mensaje oculto. Lanza ``ValueError`` si no hay ninguno."""
        with zipfile.ZipFile(carrier_path, "r") as z:
            if PAYLOAD_NAME not in z.namelist():
                raise ValueError("No se encontró información oculta en el ZIP.")
            decoded = base64.b64decode(z.read(PAYLOAD_NAME)).decode("utf-8")

        if password:
            from src.utils.crypto import decrypt_message

            decoded = decrypt_message(decoded, password)
        return decoded
