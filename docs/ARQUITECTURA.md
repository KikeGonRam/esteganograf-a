# Arquitectura

## Visión general

```
┌──────────────┐   mensaje + contraseña    ┌────────────────┐
│  GUI (PyQt5) │ ────────────────────────▶ │  utils/crypto  │  PBKDF2-SHA512 + Fernet / AES-256-GCM
│  o código    │                           └───────┬────────┘
└──────┬───────┘                                   │ texto cifrado (base64 url-safe)
       │ portadora                                 ▼
       │                        ┌──────────────────────────────────────┐
       └──────────────────────▶ │ steganografia/{image,audio,pdf,zip,  │ ──▶ archivo con el mensaje oculto
                                │ docx_steg}                           │
                                └──────────────────────────────────────┘
```

Cada módulo de `src/steganografia/` expone una clase con `encode` y `decode`. Todas aceptan una `password`
opcional; si se pasa, el mensaje se cifra con `utils/crypto.py` antes de ocultarlo y se descifra al extraerlo.

## Cifrado (`src/utils/crypto.py`)

Formato del texto cifrado, codificado en base64 url-safe:

| Bytes | Contenido |
|---|---|
| 3 | Marca `STG` |
| 1 | Versión del formato (hoy `1`) |
| 1 | Algoritmo: `1` = Fernet, `2` = AES-256-GCM |
| 16 | Sal aleatoria (distinta en cada mensaje) |
| resto | Carga: token de Fernet, o `nonce (12) + texto cifrado` para AES-GCM |

- **Clave:** PBKDF2-HMAC-SHA512, 210 000 iteraciones (recomendación de OWASP), sal aleatoria de 16 bytes.
- **Fernet:** AES-128-CBC con HMAC-SHA256. **AES:** AES-256-GCM, que autentica el mensaje.
- Contraseña incorrecta o datos alterados → `ValueError`. Algoritmo distinto al usado al cifrar → `ValueError`.

### Por qué cambió el formato (versión 0.2.0)

La versión anterior derivaba la clave con un solo `SHA-256(contraseña)` sin sal, lo que permite ataques de
diccionario rápidos y tablas precalculadas, y usaba AES-CBC sin autenticación (un atacante podía alterar el
mensaje sin que se notara). Además importaba `pycryptodome`, que no estaba en `requirements.txt`. El formato
nuevo corrige las tres cosas; no es compatible con mensajes cifrados antes.

## Portadoras

| Módulo | Dónde guarda el mensaje | Fin del mensaje |
|---|---|---|
| `image.py` | Bit menos significativo de cada valor RGB | Marcador `1111111111111110` |
| `audio.py` | Bit menos significativo de cada byte de las muestras WAV | Marcador `1111111111111110` |
| `pdf.py` | Metadato `/HiddenData` (base64) | Fin del valor |
| `zip.py` | Entrada `.hidden_payload` (base64) | Fin de la entrada |
| `docx_steg.py` | Párrafo `<!--hidden_payload:BASE64-->` | `-->` |

La capacidad de imagen y audio es **1 bit por valor** (un bit por cada byte de color o de muestra). El mensaje
se codifica en base64 antes de insertarlo, así que ocupa ~33 % más de lo que pesa el original. Si no cabe se
lanza `ValueError("... demasiado grande ...")`.

## Pruebas

| Archivo | Qué cubre |
|---|---|
| `tests/test_crypto.py` | Ida y vuelta, unicode, sal distinta, contraseña errónea, mensaje alterado, algoritmo equivocado, entradas inválidas |
| `tests/test_image_steg.py` | Texto, binario, contraseña, solo cambia el bit menos significativo, mensaje demasiado grande, imagen sin mensaje |
| `tests/test_carriers.py` | WAV, PDF, ZIP y DOCX (con y sin contraseña, sin mensaje) |

MP3 no se prueba porque requiere `ffmpeg`. La interfaz gráfica no tiene pruebas automáticas.

## Pendiente conocido

- Una CLI para automatizar sin interfaz gráfica.
- Pruebas de MP3 en un job de CI con `ffmpeg`.
- Simplificar el doble cifrado de la interfaz. Al ocultar, `gui_advanced.py` cifra el mensaje con el algoritmo
  elegido (Fernet o AES) y además pasa la contraseña al módulo de la portadora, que cifra otra vez con Fernet.
  Al extraer se deshacen las dos capas en orden inverso, y `test_gui_layers_roundtrip` fija ese flujo. Es
  coherente, pero redundante: una sola capa bastaría. Falta una prueba automática de la propia ventana.
