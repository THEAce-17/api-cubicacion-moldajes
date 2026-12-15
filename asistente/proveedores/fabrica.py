"""Selecciona el proveedor según la configuración (variable de entorno LLM_PROVIDER)."""

from django.conf import settings

from .base import ErrorProveedor, Proveedor
from .reglas import ProveedorReglas


def obtener_proveedor() -> Proveedor:
    cfg = settings.ASISTENTE
    nombre = cfg["PROVEEDOR"]
    if nombre == "reglas":
        return ProveedorReglas()
    if nombre == "claude":
        if not cfg["ANTHROPIC_API_KEY"]:
            return ProveedorReglas()  # sin clave: degradación controlada al intérprete local
        from .claude import ProveedorClaude

        return ProveedorClaude(cfg["ANTHROPIC_API_KEY"], cfg["MODELO"] or "claude-haiku-5-5", cfg["TIMEOUT"])
    if nombre == "gemini":
        if not cfg["GEMINI_API_KEY"]:
            return ProveedorReglas()
        from .openai_compat import ProveedorGemini

        return ProveedorGemini(cfg["GEMINI_API_KEY"], cfg["MODELO"], cfg["TIMEOUT"])
    if nombre == "openai":
        if not cfg["OPENAI_API_KEY"]:
            return ProveedorReglas()
        from .openai_compat import ProveedorOpenAICompat

        return ProveedorOpenAICompat(cfg["OPENAI_API_KEY"], cfg["MODELO"], cfg["OPENAI_BASE_URL"], cfg["TIMEOUT"])
    raise ErrorProveedor(f"Proveedor desconocido: {nombre}")
