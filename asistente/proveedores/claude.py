"""Proveedor Anthropic Claude con salidas estructuradas (output_format + Pydantic)."""

from __future__ import annotations

import logging

import anthropic
from pydantic import ValidationError

from asistente.esquemas import Propuesta, PropuestaSalidaIA
from asistente.prompts import SISTEMA, mensaje_usuario

from .base import ErrorProveedor, Imagen, Proveedor, Resultado

log = logging.getLogger(__name__)


class ProveedorClaude(Proveedor):
    nombre = "claude"

    def __init__(self, api_key: str, modelo: str, timeout: float = 30.0, cliente=None):
        if not api_key and cliente is None:
            raise ErrorProveedor("Falta ANTHROPIC_API_KEY en el servidor.")
        self.modelo = modelo
        # max_retries: el SDK reintenta 429/5xx con backoff exponencial.
        self.cliente = cliente or anthropic.Anthropic(api_key=api_key, timeout=timeout, max_retries=2)

    def interpretar(self, texto: str, imagen: Imagen | None = None) -> Resultado:
        contenido: list[dict] = []
        if imagen is not None:
            contenido.append({
                "type": "image",
                "source": {"type": "base64", "media_type": imagen.media_type, "data": imagen.base64},
            })
        contenido.append({"type": "text", "text": mensaje_usuario(texto)})

        try:
            respuesta = self.cliente.messages.parse(
                model=self.modelo,
                max_tokens=4096,
                system=SISTEMA,
                messages=[{"role": "user", "content": contenido}],
                output_format=PropuestaSalidaIA,
            )
        except anthropic.RateLimitError as e:
            raise ErrorProveedor("El proveedor de IA está saturado. Intenta en un minuto.", reintentable=True) from e
        except anthropic.APITimeoutError as e:
            raise ErrorProveedor("El proveedor de IA tardó demasiado en responder.", reintentable=True) from e
        except anthropic.APIStatusError as e:
            log.warning("Claude respondió %s", e.status_code)
            raise ErrorProveedor("El proveedor de IA rechazó la solicitud.") from e
        except anthropic.APIError as e:
            raise ErrorProveedor("No se pudo contactar al proveedor de IA.", reintentable=True) from e

        salida = respuesta.parsed_output
        if salida is None:
            raise ErrorProveedor("La IA no devolvió una respuesta estructurada.")
        try:
            propuesta = Propuesta.model_validate(salida.model_dump())
        except ValidationError as e:
            raise ErrorProveedor("La IA devolvió medidas fuera de rango. Revisa la descripción.") from e

        uso = getattr(respuesta, "usage", None)
        return Resultado(
            propuesta=propuesta,
            proveedor=self.nombre,
            modelo=self.modelo,
            tokens_entrada=getattr(uso, "input_tokens", 0) or 0,
            tokens_salida=getattr(uso, "output_tokens", 0) or 0,
        )
