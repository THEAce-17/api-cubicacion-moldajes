"""
Servidor MCP (Model Context Protocol) de la API de cubicación y moldajes.

Expone la API como herramientas para cualquier cliente MCP (Claude Desktop, ChatGPT, Gemini CLI,
VS Code...). El servidor actúa con la cuenta del usuario configurado: la API aplica los permisos
(cada usuario solo ve y modifica sus obras).

Diseño de seguridad (OWASP LLM 2026, "excessive agency"):
- Herramientas de lectura marcadas read_only_hint=True.
- Escritura separada (crear_obra, agregar_elementos), sin herramientas de borrado.
- interpretar_descripcion solo propone; la descripción de agregar_elementos exige confirmación del usuario.

Uso: python -m mcp_server.servidor   (transporte stdio)
"""

from __future__ import annotations

from typing import Literal

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from .cliente_api import ClienteAPI, ErrorAPI

LECTURA = ToolAnnotations(read_only_hint=True, open_world_hint=False)
ESCRITURA = ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False)

INSTRUCCIONES = """Herramientas para cubicar hormigón y moldaje de obras de edificación en Chile.
Medidas en metros. Convenciones: losa (largo, ancho, espesor), muro (largo, espesor, altura),
pilar (lado A, lado B, altura), viga (luz, base, peralte), fundacion (largo, ancho, altura).
Flujo recomendado: interpretar_descripcion -> mostrar la propuesta al usuario -> pedir confirmación ->
agregar_elementos. Nunca agregues elementos sin confirmación explícita del usuario."""


class ElementoEntrada(BaseModel):
    tipo: Literal["losa", "muro", "pilar", "viga", "fundacion"]
    codigo: str = Field(max_length=50)
    piso: str = Field(default="", max_length=30)
    largo: float = Field(gt=0, le=500)
    ancho: float = Field(gt=0, le=500)
    alto: float = Field(gt=0, le=500)
    cantidad: int = Field(default=1, ge=1, le=1000)


def crear_servidor(cliente: ClienteAPI) -> MCPServer:
    mcp = MCPServer("cubicacion-moldajes", instructions=INSTRUCCIONES, version="1.0.0",
                    website_url="https://github.com/THEAce-17/api-cubicacion-moldajes")

    def seguro(fn):
        try:
            return fn()
        except ErrorAPI as e:
            return {"error": str(e)}

    @mcp.tool(annotations=LECTURA)
    def listar_obras() -> dict:
        """Lista las obras del usuario con su id, nombre, dirección y número de elementos."""
        def _():
            datos = cliente.pedir("GET", "/obras/?page_size=100")
            return {"obras": [{k: o[k] for k in ("id", "nombre", "direccion", "total_elementos")} for o in datos["results"]]}
        return seguro(_)

    @mcp.tool(annotations=LECTURA)
    def resumen_obra(obra_id: int) -> dict:
        """Totales de hormigón (m3) y moldaje (m2) por tipo de elemento y presupuesto en pesos chilenos de una obra."""
        return seguro(lambda: cliente.pedir("GET", f"/obras/{obra_id}/resumen/"))

    @mcp.tool(annotations=LECTURA)
    def calcular_elemento(tipo: Literal["losa", "muro", "pilar", "viga", "fundacion"],
                          largo: float, ancho: float, alto: float, cantidad: int = 1) -> dict:
        """Calcula volumen de hormigón y superficie de moldaje de un elemento sin guardarlo."""
        cuerpo = {"tipo": tipo, "largo": largo, "ancho": ancho, "alto": alto, "cantidad": cantidad}
        return seguro(lambda: cliente.pedir("POST", "/calcular/", json=cuerpo, autenticado=False))

    @mcp.tool(annotations=LECTURA)
    def interpretar_descripcion(texto: str) -> dict:
        """Convierte una descripción en lenguaje de obra (ej: 'muro de 6 por 2,40, espesor 20') en una
        PROPUESTA de elementos. No guarda nada. Muestra la propuesta al usuario antes de agregarla."""
        if len(texto) > 2000:
            return {"error": "El texto supera 2000 caracteres."}
        return seguro(lambda: cliente.pedir("POST", "/asistente/interpretar/", json={"texto": texto}))

    @mcp.tool(annotations=ESCRITURA)
    def crear_obra(nombre: str, direccion: str = "", precio_hormigon_m3: int = 0, precio_moldaje_m2: int = 0) -> dict:
        """Crea una obra nueva del usuario. Pide confirmación al usuario antes de usarla."""
        cuerpo = {"nombre": nombre[:150], "direccion": direccion[:200],
                  "precio_hormigon_m3": max(0, precio_hormigon_m3), "precio_moldaje_m2": max(0, precio_moldaje_m2)}
        return seguro(lambda: cliente.pedir("POST", "/obras/", json=cuerpo))

    @mcp.tool(annotations=ESCRITURA)
    def agregar_elementos(obra_id: int, elementos: list[ElementoEntrada]) -> dict:
        """Agrega elementos a una obra en una sola operación (todo o nada, máximo 50).
        SOLO usar después de que el usuario confirmó explícitamente la lista exacta de elementos."""
        if not 1 <= len(elementos) <= 50:
            return {"error": "Envía entre 1 y 50 elementos."}
        cuerpo = {"elementos": [e.model_dump() for e in elementos]}
        def _():
            creados = cliente.pedir("POST", f"/obras/{obra_id}/elementos-lote/", json=cuerpo)
            return {"creados": len(creados), "elementos": creados}
        return seguro(_)

    return mcp


def main() -> None:
    crear_servidor(ClienteAPI.desde_entorno()).run(transport="stdio")


if __name__ == "__main__":
    main()
