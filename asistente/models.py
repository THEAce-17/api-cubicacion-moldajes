from django.conf import settings
from django.db import models


class ConsultaIA(models.Model):
    """
    Registro de auditoría y costos de cada consulta al asistente.
    Por privacidad NO guarda el texto ni la imagen enviados: solo metadatos.
    """

    class Estado(models.TextChoices):
        OK = "ok", "Correcta"
        ERROR_PROVEEDOR = "error_proveedor", "Error del proveedor"
        ENTRADA_INVALIDA = "entrada_invalida", "Entrada inválida"
        LIMITE = "limite", "Límite diario alcanzado"

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="consultas_ia")
    creado = models.DateTimeField(auto_now_add=True, db_index=True)
    proveedor = models.CharField(max_length=30)
    modelo = models.CharField(max_length=60)
    estado = models.CharField(max_length=20, choices=Estado.choices)
    con_imagen = models.BooleanField(default=False)
    largo_texto = models.PositiveIntegerField(default=0)
    elementos_propuestos = models.PositiveIntegerField(default=0)
    tokens_entrada = models.PositiveIntegerField(default=0)
    tokens_salida = models.PositiveIntegerField(default=0)
    latencia_ms = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-creado"]
        verbose_name = "consulta IA"
        verbose_name_plural = "consultas IA"

    def __str__(self):
        return f"{self.creado:%Y-%m-%d %H:%M} {self.proveedor} {self.estado}"
