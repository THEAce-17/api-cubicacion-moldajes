"""
Caso de uso "interpretar": orquesta validación, límites de costo, proveedor y auditoría.
La vista HTTP y el servidor MCP usan esta misma función (una sola fuente de reglas).
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from django.conf import settings
from django.utils import timezone

from .esquemas import Propuesta
from .models import ConsultaIA
from .proveedores.base import ErrorProveedor, Imagen
from .proveedores.fabrica import obtener_proveedor

log = logging.getLogger(__name__)


class LimiteAlcanzado(Exception):
    pass


@dataclass
class Interpretacion:
    propuesta: Propuesta
    proveedor: str
    modelo: str


def _verificar_presupuesto(usuario) -> None:
    """Tope de consultas por día (global y por usuario) para que un abuso no genere costos ilimitados."""
    hoy = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    consultas_hoy = ConsultaIA.objects.filter(creado__gte=hoy, estado=ConsultaIA.Estado.OK)
    cfg = settings.ASISTENTE
    if consultas_hoy.count() >= cfg["LIMITE_DIARIO_GLOBAL"]:
        raise LimiteAlcanzado("Se alcanzó el límite diario de consultas del asistente. Vuelve mañana.")
    if consultas_hoy.filter(usuario=usuario).count() >= cfg["LIMITE_DIARIO_USUARIO"]:
        raise LimiteAlcanzado("Alcanzaste tu límite diario de consultas al asistente.")


def interpretar(usuario, texto: str, imagen: Imagen | None) -> Interpretacion:
    proveedor = obtener_proveedor()
    registro = ConsultaIA(
        usuario=usuario, proveedor=proveedor.nombre, modelo=getattr(proveedor, "modelo", ""),
        con_imagen=imagen is not None, largo_texto=len(texto),
    )
    try:
        if proveedor.nombre != "reglas":  # el intérprete local no tiene costo
            _verificar_presupuesto(usuario)
    except LimiteAlcanzado:
        registro.estado = ConsultaIA.Estado.LIMITE
        registro.save()
        raise

    inicio = time.perf_counter()
    try:
        resultado = proveedor.interpretar(texto, imagen)
    except ErrorProveedor:
        registro.estado = ConsultaIA.Estado.ERROR_PROVEEDOR
        registro.latencia_ms = int((time.perf_counter() - inicio) * 1000)
        registro.save()
        log.warning("Fallo del proveedor %s", proveedor.nombre, exc_info=True)
        raise

    registro.estado = ConsultaIA.Estado.OK
    registro.latencia_ms = int((time.perf_counter() - inicio) * 1000)
    registro.elementos_propuestos = len(resultado.propuesta.elementos)
    registro.tokens_entrada = resultado.tokens_entrada
    registro.tokens_salida = resultado.tokens_salida
    registro.save()
    return Interpretacion(resultado.propuesta, resultado.proveedor, resultado.modelo)
