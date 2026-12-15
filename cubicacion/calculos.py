"""
Calculos de cubicacion de hormigon y superficie de moldaje.

Todas las medidas van en metros. Los resultados se entregan en m3 (volumen)
y m2 (moldaje), redondeados a 3 decimales.

Significado de las medidas segun el tipo de elemento:

| Tipo       | largo        | ancho           | alto            |
|------------|--------------|-----------------|-----------------|
| losa       | largo        | ancho           | espesor         |
| muro       | largo        | espesor         | altura          |
| pilar      | lado A       | lado B          | altura          |
| viga       | largo (luz)  | ancho (base)    | alto (peralte)  |
| fundacion  | largo        | ancho           | altura          |

Supuestos (calculo simplificado, como una cubicacion rapida en obra):
- Losa: moldaje de fondo + bordes perimetrales.
- Muro: moldaje en ambas caras + las dos cabezas.
- Pilar: moldaje en las 4 caras.
- Viga: moldaje de fondo + 2 costados (la cara superior queda libre).
- Fundacion: moldaje solo en el perimetro (el fondo es el terreno).
- No se descuentan intersecciones entre elementos ni vanos (puertas/ventanas).
"""

from decimal import ROUND_HALF_UP, Decimal

TIPOS = ("losa", "muro", "pilar", "viga", "fundacion")
TRES_DECIMALES = Decimal("0.001")


def _a_decimal(valor) -> Decimal:
    return valor if isinstance(valor, Decimal) else Decimal(str(valor))


def _redondear(valor: Decimal) -> Decimal:
    return valor.quantize(TRES_DECIMALES, rounding=ROUND_HALF_UP)


def calcular_volumen(tipo: str, largo, ancho, alto, cantidad: int = 1) -> Decimal:
    """Volumen de hormigon en m3 (todos los tipos son prismas rectangulares)."""
    _validar(tipo, largo, ancho, alto, cantidad)
    l, a, h = _a_decimal(largo), _a_decimal(ancho), _a_decimal(alto)
    return _redondear(l * a * h * cantidad)


def calcular_moldaje(tipo: str, largo, ancho, alto, cantidad: int = 1) -> Decimal:
    """Superficie de moldaje en m2 segun el tipo de elemento."""
    _validar(tipo, largo, ancho, alto, cantidad)
    l, a, h = _a_decimal(largo), _a_decimal(ancho), _a_decimal(alto)

    if tipo == "losa":
        superficie = l * a + 2 * (l + a) * h
    elif tipo == "muro":
        superficie = 2 * l * h + 2 * a * h
    elif tipo == "pilar":
        superficie = 2 * (l + a) * h
    elif tipo == "viga":
        superficie = l * a + 2 * l * h
    else:  # fundacion
        superficie = 2 * (l + a) * h

    return _redondear(superficie * cantidad)


def _validar(tipo, largo, ancho, alto, cantidad):
    if tipo not in TIPOS:
        raise ValueError(f"Tipo '{tipo}' no valido. Opciones: {', '.join(TIPOS)}")
    for nombre, valor in (("largo", largo), ("ancho", ancho), ("alto", alto)):
        if _a_decimal(valor) <= 0:
            raise ValueError(f"La medida '{nombre}' debe ser mayor que 0")
    if int(cantidad) < 1:
        raise ValueError("La cantidad debe ser al menos 1")
