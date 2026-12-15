"""
Intérprete local por reglas (sin IA, sin costo, sin enviar datos a terceros).

Entiende frases típicas de obra en español de Chile, por ejemplo:
  "muro de 6 por 2,40, espesor 20"
  "4 pilares de 30x30 de 2,5 m"
  "losa de 8 x 6, espesor 15 cm; viga V-1 luz 4 m 20x50"

Cumple dos funciones:
1. Respaldo cuando no hay clave de IA configurada (la demo siempre funciona).
2. Línea base en las evaluaciones: permite medir cuánto mejora un LLM sobre reglas.
No interpreta imágenes.
"""

from __future__ import annotations

import re
import unicodedata

from asistente.esquemas import ElementoPropuesto, Propuesta

from .base import Imagen, Proveedor, Resultado

PALABRAS_TIPO = {
    "losa": "losa", "losas": "losa", "radier": "losa", "radieres": "losa",
    "muro": "muro", "muros": "muro", "tabique": "muro", "tabiques": "muro",
    "pilar": "pilar", "pilares": "pilar", "columna": "pilar", "columnas": "pilar",
    "viga": "viga", "vigas": "viga", "cadena": "viga", "cadenas": "viga", "dintel": "viga", "dinteles": "viga",
    "fundacion": "fundacion", "fundaciones": "fundacion", "zapata": "fundacion", "zapatas": "fundacion",
    "poyo": "fundacion", "poyos": "fundacion", "dado": "fundacion", "dados": "fundacion",
}
PREFIJO = {"losa": "L", "muro": "M", "pilar": "P", "viga": "V", "fundacion": "F"}
NUMEROS_TEXTO = {
    "un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6,
    "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "doce": 12, "quince": 15, "veinte": 20,
}
# Valores típicos cuando falta un dato (se marcan con confianza baja y advertencia)
TIPICOS = {
    "losa": {"alto": 0.15}, "muro": {"ancho": 0.20, "alto": 2.40}, "pilar": {"alto": 2.40},
    "viga": {"ancho": 0.20, "alto": 0.50}, "fundacion": {"alto": 0.60},
}
NOMBRE_MEDIDA = {
    "losa": ("largo", "ancho", "espesor"), "muro": ("largo", "espesor", "altura"),
    "pilar": ("lado A", "lado B", "altura"), "viga": ("luz", "base", "peralte"),
    "fundacion": ("largo", "ancho", "altura"),
}

NUM = r"(\d+(?:[.,]\d+)?)"
UNIDAD = r"(?:\s*(mm|cms|cm|mts?|m)\b)?"
RE_TIPO = re.compile(r"\b(" + "|".join(sorted(PALABRAS_TIPO, key=len, reverse=True)) + r")\b")
RE_CODIGO = re.compile(r"\b([lmpvf]-?\d{1,3}[a-z]?)\b")
RE_PISO = re.compile(r"\b(?:piso|nivel)\s*(-?\d{1,2})\b")
RE_SUBTERRANEO = re.compile(r"\bsubterraneo\b")
RE_TRIPLE = re.compile(NUM + UNIDAD + r"\s*(?:x|por|\*)\s*" + NUM + UNIDAD + r"\s*(?:x|por|\*)\s*" + NUM + UNIDAD)
RE_PAR = re.compile(NUM + UNIDAD + r"\s*(?:x|por|\*)\s*" + NUM + UNIDAD)
RE_CANTIDAD = re.compile(r"(?<![-\w])(\d{1,3}|" + "|".join(NUMEROS_TEXTO) + r")\s+(?=" + RE_TIPO.pattern + r")")
RE_CANT_SUFIJO = re.compile(r"\bcantidad\s*:?\s*(\d{1,3})\b|\b(\d{1,3})\s*(?:unidades|unid|un)\b")


def _normalizar(texto: str) -> str:
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", sin_tildes.lower().replace("×", "x"))


def _numero(valor: str) -> float:
    return float(valor.replace(",", "."))


def _a_metros(valor: float, unidad: str | None, es_seccion: bool) -> float:
    """Convierte a metros. Sin unidad: secciones (espesor, lados, base, peralte) > 3 se asumen en cm;
    largos y alturas > 50 se asumen en cm (ej: 240 -> 2,40 m)."""
    unidad = (unidad or "").strip()
    if unidad == "mm":
        return valor / 1000
    if unidad in ("cm", "cms"):
        return valor / 100
    if unidad.startswith("m"):
        return valor
    if es_seccion and valor > 3:
        return valor / 100
    if not es_seccion and valor > 50:
        return valor / 100
    return valor


def _medida_con_palabra(segmento: str, palabras: str, es_seccion: bool) -> float | None:
    """Busca "espesor 20", "alto: 2,4" o la forma inversa "20 de espesor", "4 m de largo"."""
    m = re.search(r"\b(?:" + palabras + r")\s*(?:de|:|=)?\s*" + NUM + UNIDAD, segmento)
    if m:
        return _a_metros(_numero(m.group(1)), m.group(2), es_seccion)
    m = re.search(NUM + UNIDAD + r"\s*(?:de\s+)?(?:" + palabras + r")\b", segmento)
    return _a_metros(_numero(m.group(1)), m.group(2), es_seccion) if m else None


def _dividir_en_segmentos(texto: str) -> list[str]:
    """Separa por ; . saltos de línea y cada vez que aparece un nuevo tipo de elemento."""
    partes = re.split(r"[;\n]|(?<!\d)[.](?!\d)", texto)
    segmentos: list[str] = []
    for parte in partes:
        inicios = [m.start() for m in RE_TIPO.finditer(parte)]
        if not inicios:
            if segmentos and parte.strip():
                segmentos[-1] += " " + parte  # datos que continúan el elemento anterior
            continue
        # incluir la cantidad que antecede al tipo ("4 pilares")
        # "dados de fundacion", "muro de contencion": un tipo seguido de "de <tipo>" es un solo elemento
        filtrados = []
        for m in RE_TIPO.finditer(parte):
            if filtrados and re.fullmatch(r"\s*de\s*", parte[filtrados[-1].end():m.start()]):
                continue
            filtrados.append(m)
        inicios = [m.start() for m in filtrados]
        cortes = []
        for inicio in inicios:
            previo = re.search(
                r"(\b[lmpvf]-?\d{1,3}[a-z]?\s+|(?<![-\w])(?:\d{1,3}|" + "|".join(NUMEROS_TEXTO) + r")\s+)$",
                parte[:inicio],
            )
            cortes.append(previo.start() if previo else inicio)
        cortes[0] = 0
        for i, corte in enumerate(cortes):
            fin = cortes[i + 1] if i + 1 < len(cortes) else len(parte)
            trozo = parte[corte:fin].strip(" ,y")
            if trozo:
                segmentos.append(trozo)
    return segmentos


def _interpretar_segmento(seg: str, contadores: dict[str, int]) -> tuple[ElementoPropuesto | None, list[str]]:
    advertencias: list[str] = []
    m_tipo = RE_TIPO.search(seg)
    if not m_tipo:
        return None, advertencias
    tipo = PALABRAS_TIPO[m_tipo.group(1)]

    cantidad = 1
    m_cant = RE_CANTIDAD.search(seg)
    if m_cant:
        valor = m_cant.group(1)
        cantidad = NUMEROS_TEXTO.get(valor) or int(valor)
    elif (m_suf := RE_CANT_SUFIJO.search(seg)):
        cantidad = int(m_suf.group(1) or m_suf.group(2))

    m_cod = RE_CODIGO.search(seg)
    if m_cod:
        codigo = m_cod.group(1).upper()
        if "-" not in codigo:
            codigo = codigo[0] + "-" + codigo[1:]
    else:
        contadores[tipo] = contadores.get(tipo, 0) + 1
        codigo = f"{PREFIJO[tipo]}-{contadores[tipo]}"

    piso = ""
    if (m_piso := RE_PISO.search(seg)):
        piso = f"Piso {m_piso.group(1)}"
    elif RE_SUBTERRANEO.search(seg):
        piso = "Subterráneo"

    # Quitar código y piso para que sus números no se confundan con medidas
    limpio = RE_CODIGO.sub(" ", RE_PISO.sub(" ", seg))
    if m_cant:
        limpio = limpio.replace(m_cant.group(0), " ", 1)
    limpio = RE_CANT_SUFIJO.sub(" ", limpio)

    largo = ancho = alto = None
    seccion = {"losa": (False, False, True), "muro": (False, True, False), "pilar": (True, True, False),
               "viga": (False, True, True), "fundacion": (True, True, True)}[tipo]

    # 1) Palabras explícitas
    espesor = _medida_con_palabra(limpio, r"espesor|e", True)
    altura = _medida_con_palabra(limpio, r"altura|alto|h", tipo in ("viga", "losa"))
    peralte = _medida_con_palabra(limpio, r"peralte", True)
    base = _medida_con_palabra(limpio, r"base", True)
    luz = _medida_con_palabra(limpio, r"luz|largo|longitud", False)
    ancho_pal = _medida_con_palabra(limpio, r"ancho", tipo != "losa" and tipo != "fundacion")

    # quitar las medidas con palabra para buscar pares/tríos en el resto
    palabras_medida = r"(?:espesor|e|altura|alto|h|peralte|base|luz|largo|longitud|ancho)"
    resto = re.sub(r"\b" + palabras_medida + r"\s*(?:de|:|=)?\s*" + NUM + UNIDAD, " ", limpio)
    resto = re.sub(NUM + UNIDAD + r"\s*(?:de\s+)?" + palabras_medida + r"\b", " ", resto)

    if (m3 := RE_TRIPLE.search(resto)):
        vals = [(_numero(m3.group(i)), m3.group(i + 1)) for i in (1, 3, 5)]
        largo, ancho, alto = (_a_metros(v, u, s) for (v, u), s in zip(vals, seccion))
    elif (m2 := RE_PAR.search(resto)):
        (a, ua), (b, ub) = (_numero(m2.group(1)), m2.group(2)), (_numero(m2.group(3)), m2.group(4))
        if tipo == "losa":
            largo, ancho = _a_metros(a, ua, False), _a_metros(b, ub, False)
        elif tipo == "fundacion":
            largo, ancho = _a_metros(a, ua, True), _a_metros(b, ub, True)
        elif tipo == "muro":
            largo, alto = _a_metros(a, ua, False), _a_metros(b, ub, False)
        elif tipo == "pilar":
            largo, ancho = _a_metros(a, ua, True), _a_metros(b, ub, True)
        else:  # viga: par = sección base x peralte
            ancho, alto = _a_metros(a, ua, True), _a_metros(b, ub, True)
        resto = resto.replace(m2.group(0), " ", 1)

    # Números sueltos restantes con unidad o "de N"
    sueltos = [(_numero(n), u) for n, u in re.findall(NUM + UNIDAD, resto)]

    if tipo == "losa":
        alto = espesor or alto
        largo, ancho = luz or largo, ancho_pal or ancho
        if alto is None and sueltos:
            v, u = sueltos.pop(0)
            alto = _a_metros(v, u, True)
    elif tipo == "muro":
        ancho = espesor or ancho_pal or ancho
        largo, alto = luz or largo, altura or alto
        if ancho is None and sueltos:
            v, u = sueltos.pop(0)
            ancho = _a_metros(v, u, True)
    elif tipo == "pilar":
        alto = altura or alto
        if alto is None and sueltos:
            v, u = sueltos.pop(0)
            alto = _a_metros(v, u, False)
    elif tipo == "viga":
        ancho, alto = base or ancho, peralte or altura or alto
        largo = luz or largo
        if largo is None and sueltos:
            v, u = sueltos.pop(0)
            largo = _a_metros(v, u, False)
    else:  # fundacion
        alto = altura or espesor or alto
        largo, ancho = luz or largo, ancho_pal or ancho
        if alto is None and sueltos:
            v, u = sueltos.pop(0)
            alto = _a_metros(v, u, False)

    # Completar faltantes con valores típicos (confianza baja + advertencia)
    confianza = "alta"
    notas = []
    valores = {"largo": largo, "ancho": ancho, "alto": alto}
    for i, campo in enumerate(("largo", "ancho", "alto")):
        if valores[campo] is None:
            tipico = TIPICOS[tipo].get(campo)
            if tipico is None:
                advertencias.append(f"{codigo}: falta {NOMBRE_MEDIDA[tipo][i]}; no se pudo interpretar el elemento.")
                return None, advertencias
            valores[campo] = tipico
            confianza = "baja"
            notas.append(f"{NOMBRE_MEDIDA[tipo][i]} asumido {tipico:g} m")
            advertencias.append(f"{codigo}: no se indicó {NOMBRE_MEDIDA[tipo][i]}, se asumió {tipico:g} m.")

    try:
        elemento = ElementoPropuesto(
            tipo=tipo, codigo=codigo, piso=piso, cantidad=cantidad, confianza=confianza,
            nota="; ".join(notas), **{k: round(v, 3) for k, v in valores.items()},
        )
    except ValueError:
        advertencias.append(f"{codigo}: medidas fuera de rango.")
        return None, advertencias
    return elemento, advertencias


class ProveedorReglas(Proveedor):
    nombre = "reglas"
    acepta_imagenes = False

    def __init__(self):
        self.modelo = "reglas-v1"

    def interpretar(self, texto: str, imagen: Imagen | None = None) -> Resultado:
        elementos: list[ElementoPropuesto] = []
        advertencias: list[str] = []
        if imagen is not None:
            advertencias.append("El intérprete local no lee imágenes: configura un proveedor de IA para usar planos.")
        contadores: dict[str, int] = {}
        for seg in _dividir_en_segmentos(_normalizar(texto)):
            elemento, avisos = _interpretar_segmento(seg, contadores)
            advertencias.extend(avisos)
            if elemento:
                elementos.append(elemento)
        if not elementos and not advertencias:
            advertencias.append("No se reconocieron elementos de hormigón (losa, muro, pilar, viga o fundación).")
        return Resultado(
            propuesta=Propuesta(elementos=elementos[:50], advertencias=advertencias[:10]),
            proveedor=self.nombre,
            modelo=self.modelo,
        )
