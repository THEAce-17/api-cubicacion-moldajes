"""
Evaluación offline del asistente sobre casos reales de obra (asistente/evals/casos.json).

Métricas:
- Exactitud por caso: el caso pasa si los elementos propuestos coinciden 1 a 1 con los esperados
  (mismo tipo, misma cantidad y medidas dentro de la tolerancia).
- Precisión y recall por elemento: cuántos elementos propuestos son correctos y cuántos esperados se encontraron.
- Latencia y tokens: costo y velocidad de cada proveedor.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

from asistente.proveedores.base import ErrorProveedor, Proveedor

CASOS = Path(__file__).with_name("casos.json")
TOLERANCIA_RELATIVA = 0.02
TOLERANCIA_ABSOLUTA = 0.005  # 5 mm


def cargar_casos(ruta: Path = CASOS) -> list[dict]:
    return json.loads(ruta.read_text(encoding="utf-8"))


def _cerca(a: float, b: float) -> bool:
    return abs(a - b) <= max(TOLERANCIA_ABSOLUTA, TOLERANCIA_RELATIVA * abs(b))


def coincide(obtenido: dict, esperado: dict) -> bool:
    return (
        obtenido["tipo"] == esperado["tipo"]
        and int(obtenido["cantidad"]) == int(esperado["cantidad"])
        and all(_cerca(float(obtenido[k]), float(esperado[k])) for k in ("largo", "ancho", "alto"))
    )


def emparejar(obtenidos: list[dict], esperados: list[dict]) -> int:
    """Cantidad de coincidencias 1 a 1 (emparejamiento voraz)."""
    libres = list(obtenidos)
    aciertos = 0
    for esp in esperados:
        for i, obt in enumerate(libres):
            if coincide(obt, esp):
                aciertos += 1
                libres.pop(i)
                break
    return aciertos


@dataclass
class ResultadoCaso:
    id: str
    paso: bool
    aciertos: int
    propuestos: int
    esperados: int
    latencia_ms: int
    error: str = ""


@dataclass
class Reporte:
    proveedor: str
    modelo: str
    casos: list[ResultadoCaso] = field(default_factory=list)
    tokens_entrada: int = 0
    tokens_salida: int = 0

    @property
    def exactitud(self) -> float:
        return sum(c.paso for c in self.casos) / len(self.casos) if self.casos else 0.0

    @property
    def precision(self) -> float:
        propuestos = sum(c.propuestos for c in self.casos)
        return sum(c.aciertos for c in self.casos) / propuestos if propuestos else 1.0

    @property
    def recall(self) -> float:
        esperados = sum(c.esperados for c in self.casos)
        return sum(c.aciertos for c in self.casos) / esperados if esperados else 1.0

    @property
    def latencia_media_ms(self) -> int:
        return int(sum(c.latencia_ms for c in self.casos) / len(self.casos)) if self.casos else 0

    def a_markdown(self) -> str:
        filas = "\n".join(
            f"| {c.id} | {'✅' if c.paso else '❌'} | {c.aciertos}/{c.esperados} | {c.propuestos} | {c.latencia_ms} | {c.error} |"
            for c in self.casos
        )
        return (
            f"## Evaluación: {self.proveedor} ({self.modelo})\n\n"
            f"| Métrica | Valor |\n|---|---|\n"
            f"| Exactitud por caso | {self.exactitud:.0%} ({sum(c.paso for c in self.casos)}/{len(self.casos)}) |\n"
            f"| Precisión por elemento | {self.precision:.0%} |\n"
            f"| Recall por elemento | {self.recall:.0%} |\n"
            f"| Latencia media | {self.latencia_media_ms} ms |\n"
            f"| Tokens (entrada / salida) | {self.tokens_entrada} / {self.tokens_salida} |\n\n"
            f"| Caso | Pasa | Aciertos | Propuestos | ms | Error |\n|---|---|---|---|---|---|\n{filas}\n"
        )


def evaluar(proveedor: Proveedor, casos: list[dict] | None = None) -> Reporte:
    casos = casos if casos is not None else cargar_casos()
    reporte = Reporte(proveedor=proveedor.nombre, modelo=getattr(proveedor, "modelo", "?"))
    for caso in casos:
        inicio = time.perf_counter()
        error = ""
        obtenidos: list[dict] = []
        try:
            resultado = proveedor.interpretar(caso["texto"])
            obtenidos = [e.model_dump() for e in resultado.propuesta.elementos]
            reporte.tokens_entrada += resultado.tokens_entrada
            reporte.tokens_salida += resultado.tokens_salida
        except ErrorProveedor as e:
            error = str(e)
        latencia = int((time.perf_counter() - inicio) * 1000)
        esperados = caso["esperado"]
        aciertos = emparejar(obtenidos, esperados)
        paso = not error and aciertos == len(esperados) == len(obtenidos)
        reporte.casos.append(ResultadoCaso(caso["id"], paso, aciertos, len(obtenidos), len(esperados), latencia, error))
    return reporte
