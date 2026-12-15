"""
Proveedor compatible con la API de OpenAI (Chat Completions + Structured Outputs).

Sirve para OpenAI y para cualquier servicio con API compatible cambiando OPENAI_BASE_URL
(por ejemplo DeepSeek, Qwen/DashScope, Groq u OpenRouter), siempre que el modelo elegido
soporte `response_format` con JSON Schema.
"""

from __future__ import annotations

import json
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
        except openai.BadRequestError as e:
            # Algunos endpoints compatibles no aceptan JSON Schema estricto: reintento en modo JSON simple.
            log.info("Esquema estricto rechazado (%s); reintentando en modo json_object", e.status_code)
            return self._interpretar_json_simple(contenido)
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


    def _interpretar_json_simple(self, contenido: list[dict]) -> Resultado:
        esquema = json.dumps(PropuestaSalidaIA.model_json_schema(), ensure_ascii=False)
        sistema = f"{SISTEMA}\nResponde SOLO con un objeto JSON válido que cumpla este JSON Schema:\n{esquema}"
        try:
            completion = self.cliente.chat.completions.create(
                model=self.modelo,
                messages=[{"role": "system", "content": sistema}, {"role": "user", "content": contenido}],
                response_format={"type": "json_object"},
            )
        except openai.APIError as e:
            raise ErrorProveedor("El proveedor de IA rechazó la solicitud.") from e
        texto = completion.choices[0].message.content or ""
        try:
            propuesta = Propuesta.model_validate(PropuestaSalidaIA.model_validate_json(texto).model_dump())
        except ValidationError as e:
            raise ErrorProveedor("La IA devolvió una respuesta con formato inválido.") from e
        uso = getattr(completion, "usage", None)
        return Resultado(propuesta, self.nombre, self.modelo,
                         getattr(uso, "prompt_tokens", 0) or 0, getattr(uso, "completion_tokens", 0) or 0)


GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


class ProveedorGemini(ProveedorOpenAICompat):
    """Google Gemini a través de su endpoint compatible con OpenAI (plan gratuito disponible).

    Ojo: en el plan gratuito Google puede usar y revisar los datos enviados; usar solo datos de prueba."""

    nombre = "gemini"

    def __init__(self, api_key: str, modelo: str = "", timeout: float = 30.0, cliente=None):
        if not api_key and cliente is None:
            raise ErrorProveedor("Falta GEMINI_API_KEY en el servidor.")
        super().__init__(api_key, modelo or "gemini-3.6-flash", GEMINI_BASE_URL, timeout, cliente)
