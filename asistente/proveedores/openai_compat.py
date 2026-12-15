"""
Proveedor compatible con la API de OpenAI (Chat Completions + Structured Outputs).

Sirve para OpenAI y para cualquier servicio con API compatible cambiando OPENAI_BASE_URL
(por ejemplo DeepSeek, Qwen/DashScope, Groq u OpenRouter), siempre que el modelo elegido
soporte `response_format` con JSON Schema.
"""

from __future__ import annotations

import logging

import openai
from pydantic import ValidationError

from asistente.esquemas import Propuesta, PropuestaSalidaIA
from asistente.prompts import SISTEMA, mensaje_usuario

from .base import ErrorProveedor, Imagen, Proveedor, Resultado

log = logging.getLogger(__name__)


class ProveedorOpenAICompat(Proveedor):
    nombre = "openai"

    def __init__(self, api_key: str, modelo: str, base_url: str | None = None, timeout: float = 30.0, cliente=None):
        if not api_key and cliente is None:
            raise ErrorProveedor("Falta OPENAI_API_KEY en el servidor.")
        if not modelo:
            raise ErrorProveedor("Falta LLM_MODEL: indica el modelo del proveedor compatible con OpenAI.")
        self.modelo = modelo
        self.cliente = cliente or openai.OpenAI(api_key=api_key, base_url=base_url or None, timeout=timeout, max_retries=2)

    def interpretar(self, texto: str, imagen: Imagen | None = None) -> Resultado:
        contenido: list[dict] = [{"type": "text", "text": mensaje_usuario(texto)}]
        if imagen is not None:
            contenido.append({
                "type": "image_url",
                "image_url": {"url": f"data:{imagen.media_type};base64,{imagen.base64}"},
            })

        try:
            completion = self.cliente.chat.completions.parse(
                model=self.modelo,
                messages=[
                    {"role": "system", "content": SISTEMA},
                    {"role": "user", "content": contenido},
                ],
                response_format=PropuestaSalidaIA,
            )
        except openai.RateLimitError as e:
            raise ErrorProveedor("El proveedor de IA está saturado o sin saldo. Intenta más tarde.", reintentable=True) from e
        except openai.APITimeoutError as e:
            raise ErrorProveedor("El proveedor de IA tardó demasiado en responder.", reintentable=True) from e
        except openai.APIStatusError as e:
            log.warning("Proveedor OpenAI-compatible respondió %s", e.status_code)
            raise ErrorProveedor("El proveedor de IA rechazó la solicitud.") from e
        except openai.APIError as e:
            raise ErrorProveedor("No se pudo contactar al proveedor de IA.", reintentable=True) from e

        mensaje = completion.choices[0].message
        if getattr(mensaje, "refusal", None):
            raise ErrorProveedor("La IA se negó a procesar la solicitud.")
        if mensaje.parsed is None:
            raise ErrorProveedor("La IA no devolvió una respuesta estructurada.")
        try:
            propuesta = Propuesta.model_validate(mensaje.parsed.model_dump())
        except ValidationError as e:
            raise ErrorProveedor("La IA devolvió medidas fuera de rango. Revisa la descripción.") from e

        uso = getattr(completion, "usage", None)
        return Resultado(
            propuesta=propuesta,
            proveedor=self.nombre,
            modelo=self.modelo,
            tokens_entrada=getattr(uso, "prompt_tokens", 0) or 0,
            tokens_salida=getattr(uso, "completion_tokens", 0) or 0,
        )
