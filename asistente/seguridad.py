"""
Validación de entradas del asistente (OWASP LLM 2026: LLM01 prompt injection, LLM10 unbounded consumption).

- Texto: largo máximo, sin caracteres de control y sin etiquetas que imiten el delimitador del prompt.
- Imagen: tipo real verificado por contenido (no por la extensión), tamaño y dimensiones máximas;
  se re-codifica (elimina metadatos EXIF como la ubicación GPS) y se reduce para controlar el costo.
"""

from __future__ import annotations

import io
import re

from django.conf import settings
from PIL import Image as PILImage
from PIL import ImageOps, UnidentifiedImageError

from asistente.proveedores.base import Imagen

FORMATOS_PERMITIDOS = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
LADO_MAXIMO_ENTRADA = 8000   # px: rechaza imágenes absurdas (posibles "bombas de descompresión")
LADO_MAXIMO_SALIDA = 1568    # px: suficiente para leer un plano, controla tokens y costo
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
DELIMITADOR = re.compile(r"</?\s*entrada_usuario\s*>", re.IGNORECASE)


class EntradaInvalida(ValueError):
    """Error de validación con mensaje seguro para el usuario."""


def limpiar_texto(texto: str | None) -> str:
    texto = (texto or "").strip()
    maximo = settings.ASISTENTE["MAX_CARACTERES"]
    if len(texto) > maximo:
        raise EntradaInvalida(f"El texto supera el máximo de {maximo} caracteres.")
    texto = CONTROL.sub(" ", texto)
    return DELIMITADOR.sub(" ", texto)  # evita que el usuario "cierre" el bloque de datos del prompt


def validar_imagen(archivo) -> Imagen | None:
    if not archivo:
        return None
    maximo = settings.ASISTENTE["MAX_IMAGEN_BYTES"]
    if archivo.size > maximo:
        raise EntradaInvalida(f"La imagen supera el máximo de {maximo // (1024 * 1024)} MB.")

    datos = archivo.read()
    PILImage.MAX_IMAGE_PIXELS = LADO_MAXIMO_ENTRADA * LADO_MAXIMO_ENTRADA
    try:
        with PILImage.open(io.BytesIO(datos)) as img:
            formato = img.format
            img.verify()  # detecta archivos corruptos o manipulados
        if formato not in FORMATOS_PERMITIDOS:
            raise EntradaInvalida("Formato no permitido. Usa JPG, PNG o WEBP.")
        with PILImage.open(io.BytesIO(datos)) as img:
            if max(img.size) > LADO_MAXIMO_ENTRADA:
                raise EntradaInvalida("La imagen es demasiado grande en píxeles.")
            img = ImageOps.exif_transpose(img)  # respeta la orientación de fotos del celular
            img = img.convert("RGB")
            img.thumbnail((LADO_MAXIMO_SALIDA, LADO_MAXIMO_SALIDA))
            salida = io.BytesIO()
            img.save(salida, format="JPEG", quality=88)  # re-codificar: elimina EXIF y cualquier contenido extra
    except EntradaInvalida:
        raise
    except (UnidentifiedImageError, OSError, PILImage.DecompressionBombError, SyntaxError) as e:
        raise EntradaInvalida("El archivo no es una imagen válida.") from e
    return Imagen(datos=salida.getvalue(), media_type="image/jpeg")
