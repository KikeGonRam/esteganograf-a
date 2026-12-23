# Esteganografía Avanzada

![Interfaz principal](image/1image.png)

Oculta mensajes y archivos dentro de **imágenes, audio WAV/MP3, PDF, ZIP y DOCX**, con cifrado opcional por
contraseña y una interfaz gráfica en PyQt5. Proyecto de estudio sobre esteganografía y criptografía aplicada.

[![CI](https://github.com/KikeGonRam/esteganograf-a/actions/workflows/ci.yml/badge.svg)](https://github.com/KikeGonRam/esteganograf-a/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12%20%7C%203.13-blue?logo=python)
![Cobertura](https://img.shields.io/badge/cobertura%20del%20n%C3%BAcleo-%E2%89%A590%25-brightgreen)
![Licencia](https://img.shields.io/badge/licencia-MIT-lightgrey)

## Qué hace

| Portadora | Técnica | ¿Cifrado con contraseña? |
|---|---|---|
| Imagen (PNG/BMP) | LSB: cambia el bit menos significativo de cada canal de color | Sí |
| Audio WAV | LSB sobre las muestras | Sí |
| Audio MP3 | Convierte a WAV, oculta y vuelve a MP3 (necesita `ffmpeg`) | Sí |
| PDF | Metadato personalizado `/HiddenData` | Sí |
| ZIP | Entrada extra `.hidden_payload` | Sí |
| DOCX | Párrafo `<!--hidden_payload:…-->` al final del documento | Sí |

El cifrado es opcional y se hace **antes** de ocultar: PBKDF2-HMAC-SHA512 con sal aleatoria para derivar la
clave, y después Fernet o AES-256-GCM (que detecta si el mensaje fue alterado). Detalles en
[`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md).

La interfaz gráfica añade vista previa, comparación de hashes y tamaños, historial de operaciones, temas
claro/oscuro e idioma español/inglés. Si hay un MongoDB local en el puerto 27017, guarda el historial allí; si no
lo hay, la aplicación funciona igual.

![Pestaña de análisis](image/2image.png)

## Instalación

Necesitas Python 3.12 o superior.

```bash
git clone https://github.com/KikeGonRam/esteganograf-a.git
cd esteganograf-a
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate

pip install -r requirements-gui.txt   # núcleo + interfaz gráfica (PyQt5)
# Solo la biblioteca, sin interfaz:  pip install -r requirements.txt
```

Para MP3 instala además [ffmpeg](https://ffmpeg.org/) y asegúrate de que esté en el `PATH`.

## Uso

### Interfaz gráfica

```bash
python src/steganografia/gui_advanced.py
```

Pestañas **Ocultar**, **Extraer**, **Análisis** e **Historial**. Los archivos modificados se guardan en una
subcarpeta nueva de `salidas_steg/` (por fecha y hora) y el original no se toca.

### Como biblioteca

```python
from src.steganografia.image import ImageSteganography

# Ocultar un mensaje cifrado en una imagen
ImageSteganography.encode("portada.png", "oculta.png", "Mi mensaje", password="clave")

# Recuperarlo
print(ImageSteganography.decode("oculta.png", password="clave"))   # -> "Mi mensaje"
```

Las demás portadoras tienen la misma forma (`AudioSteganography`, `PDFSteganography`, `ZipSteganography`,
`DocxSteganography`). Con una contraseña incorrecta o datos alterados se lanza `ValueError`; nunca se devuelve
texto basura.

## Pruebas y calidad

```bash
pip install -r requirements-dev.txt
pytest --cov        # falla si la cobertura del núcleo baja del 90 %
ruff check .        # lint
pip-audit -r requirements.txt   # vulnerabilidades conocidas en dependencias
```

GitHub Actions ejecuta lo mismo en cada push y pull request ([`ci.yml`](.github/workflows/ci.yml)): lint,
pruebas en Python 3.12 y 3.13, y auditoría de dependencias. Las interfaces gráficas no se miden en la cobertura
porque necesitan pantalla.

## Estructura

```
src/
  steganografia/   image.py, audio.py, pdf.py, zip.py, docx_steg.py, gui*.py
  utils/crypto.py  cifrado con contraseña
tests/             pruebas de cifrado y de cada portadora
docs/              arquitectura y decisiones de diseño
image/             capturas de pantalla
```

## Limitaciones (importante)

- **Esteganografía no es cifrado.** Ocultar un mensaje evita que se note, pero quien sospeche puede
  buscarlo. Por eso conviene usar siempre contraseña.
- **LSB no sobrevive a la compresión con pérdida.** Guarda las imágenes en PNG o BMP; si se recomprimen como JPG
  el mensaje se pierde. Un análisis estadístico puede detectar la presencia de datos ocultos.
- **El párrafo de DOCX y el metadato de PDF son visibles** para quien sepa dónde mirar.
- Los mensajes cifrados con versiones anteriores (antes de la 0.2.0, que usaban SHA-256 sin sal) ya **no se
  pueden descifrar**: el formato cambió para que fuera seguro.
- La interfaz gráfica no tiene pruebas automáticas.

## Licencia

MIT. Úsalo con fines educativos y para proteger tu propia información; no para ocultar actividades ilegales.

Desarrollado por [KikeGonRam](https://github.com/KikeGonRam).
