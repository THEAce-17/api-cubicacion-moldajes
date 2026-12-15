"""
Contrato de salida del asistente.

El modelo de IA NUNCA escribe en la base de datos: solo devuelve una
`Propuesta` que se valida aquí (tipos, rangos y tamaño) y que el usuario
revisa y confirma antes de guardarla (OWASP LLM 2026: excessive agency).
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TipoElemento = Literal["losa", "muro", "pilar", "viga", "fundacion"]
Confianza = Literal["alta", "media", "baja"]

MAX_ELEMENTOS = 50
MAX_MEDIDA_M = 500  # ningún elemento de hormigón razonable supera 500 m en una dimensión


class ElementoPropuesto(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: TipoElemento = Field(description="Tipo de elemento de hormigón armado.")
    codigo: str = Field(max_length=50, description="Código del elemento, ej: M-1, L-2. Si no se indica, inventa uno correlativo.")
    piso: str = Field(default="", max_length=30, description="Piso o sector si se menciona; si no, cadena vacía.")
    largo: float = Field(gt=0, le=MAX_MEDIDA_M, description="Primera medida en METROS (ver convenciones por tipo).")
    ancho: float = Field(gt=0, le=MAX_MEDIDA_M, description="Segunda medida en METROS (ver convenciones por tipo).")
    alto: float = Field(gt=0, le=MAX_MEDIDA_M, description="Tercera medida en METROS (ver convenciones por tipo).")
    cantidad: int = Field(ge=1, le=1000, description="Número de elementos iguales.")
    confianza: Confianza = Field(description="alta si todas las medidas fueron explícitas; media si se asumió algo; baja si se adivinó.")
    nota: str = Field(default="", max_length=200, description="Supuestos tomados, en español y en una frase.")


class Propuesta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    elementos: list[ElementoPropuesto] = Field(max_length=MAX_ELEMENTOS)
    advertencias: list[str] = Field(
        default_factory=list,
        max_length=10,
        description="Ambigüedades o datos faltantes que el usuario debe revisar, en español.",
    )


# --- Esquema "de transporte" que se envía a los proveedores -------------------------------
# Los modos de salida estructurada de cada proveedor aceptan subconjuntos distintos de
# JSON Schema (rangos, largos máximos, valores por defecto). Por eso se envía este esquema
# mínimo (todos los campos obligatorios, sin restricciones numéricas) y luego la respuesta
# se valida con `Propuesta`, que sí tiene todas las reglas. Validación en el servidor,
# nunca confiar en la salida del modelo.


class ElementoSalidaIA(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: TipoElemento
    codigo: str
    piso: str
    largo: float
    ancho: float
    alto: float
    cantidad: int
    confianza: Confianza
    nota: str


class PropuestaSalidaIA(BaseModel):
    model_config = ConfigDict(extra="forbid")

    elementos: list[ElementoSalidaIA]
    advertencias: list[str]


for _campo, _info in ElementoPropuesto.model_fields.items():
    if _info.description and _campo in ElementoSalidaIA.model_fields:
        ElementoSalidaIA.model_fields[_campo].description = _info.description
ElementoSalidaIA.model_rebuild(force=True)
PropuestaSalidaIA.model_fields["advertencias"].description = Propuesta.model_fields["advertencias"].description
PropuestaSalidaIA.model_rebuild(force=True)
