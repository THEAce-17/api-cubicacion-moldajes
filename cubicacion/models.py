from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models

from . import calculos

MEDIDA_MINIMA = [MinValueValidator(Decimal("0.001"))]


class Obra(models.Model):
    """Proyecto de construccion que agrupa elementos a cubicar."""

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="obras")
    nombre = models.CharField(max_length=150)
    direccion = models.CharField(max_length=200, blank=True)
    descripcion = models.TextField(blank=True)
    precio_hormigon_m3 = models.DecimalField(
        "Precio hormigon (CLP/m3)", max_digits=12, decimal_places=0, default=0,
        validators=[MinValueValidator(0)],
    )
    precio_moldaje_m2 = models.DecimalField(
        "Precio moldaje (CLP/m2)", max_digits=12, decimal_places=0, default=0,
        validators=[MinValueValidator(0)],
    )
    desperdicio_hormigon_pct = models.DecimalField(
        "Desperdicio de hormigon (%)", max_digits=5, decimal_places=2, default=Decimal("5.00"),
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-creado"]

    def __str__(self):
        return self.nombre


class Elemento(models.Model):
    """Elemento de hormigon armado perteneciente a una obra."""

    class Tipo(models.TextChoices):
        LOSA = "losa", "Losa"
        MURO = "muro", "Muro"
        PILAR = "pilar", "Pilar"
        VIGA = "viga", "Viga"
        FUNDACION = "fundacion", "Fundacion"

    obra = models.ForeignKey(Obra, on_delete=models.CASCADE, related_name="elementos")
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    codigo = models.CharField("Codigo (ej: M-1, L-2)", max_length=50)
    piso = models.CharField(max_length=30, blank=True)
    largo = models.DecimalField("Largo (m)", max_digits=8, decimal_places=3, validators=MEDIDA_MINIMA)
    ancho = models.DecimalField("Ancho / espesor (m)", max_digits=8, decimal_places=3, validators=MEDIDA_MINIMA)
    alto = models.DecimalField("Alto / espesor (m)", max_digits=8, decimal_places=3, validators=MEDIDA_MINIMA)
    cantidad = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["obra", "tipo", "codigo"]

    def __str__(self):
        return f"{self.get_tipo_display()} {self.codigo}"

    @property
    def volumen_m3(self) -> Decimal:
        return calculos.calcular_volumen(self.tipo, self.largo, self.ancho, self.alto, self.cantidad)

    @property
    def moldaje_m2(self) -> Decimal:
        return calculos.calcular_moldaje(self.tipo, self.largo, self.ancho, self.alto, self.cantidad)
