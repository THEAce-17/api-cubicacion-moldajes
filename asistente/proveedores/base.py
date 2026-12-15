"""Interfaz común para los proveedores de interpretación (patrón Adapter/Strategy)."""

from __future__ import annotations

import base64
from abc import ABC, abstractmethod
from dataclasses import dataclass

from asistente.esquemas import Propuesta


@dataclass(frozen=True)
class Imagen:
    """Imagen ya validada y re-codificada por `asistente.seguridad`."""

    datos: bytes
    media_type: str  # image/jpeg | image/png | image/webp

    @property
    def base64(self) -> str:
        return base64.standard_b64encode(self.datos).decode("ascii")


@dataclass
class Resultado:
    propuesta: Propuesta
    proveedor: str
    modelo: str
    tokens_entrada: int = 0
    tokens_salida: int = 0


class ErrorProveedor(Exception):
    """Fallo del proveedor (red, cuota, respuesta inválida). El mensaje es seguro para mostrar."""

    def __init__(self, mensaje: str, *, reintentable: bool = False):
        super().__init__(mensaje)
        self.reintentable = reintentable


class Proveedor(ABC):
    nombre: str = "base"
    acepta_imagenes: bool = True

    @abstractmethod
    def interpretar(self, texto: str, imagen: Imagen | None = None) -> Resultado:
        """Convierte texto y/o imagen en una Propuesta validada."""
