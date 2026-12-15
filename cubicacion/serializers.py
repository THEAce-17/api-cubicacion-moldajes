from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from . import calculos
from .models import Elemento, Obra

User = get_user_model()


class RegistroSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ["id", "username", "email", "password"]

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class ElementoSerializer(serializers.ModelSerializer):
    volumen_m3 = serializers.DecimalField(max_digits=12, decimal_places=3, read_only=True)
    moldaje_m2 = serializers.DecimalField(max_digits=12, decimal_places=3, read_only=True)

    class Meta:
        model = Elemento
        fields = [
            "id", "obra", "tipo", "codigo", "piso",
            "largo", "ancho", "alto", "cantidad",
            "volumen_m3", "moldaje_m2", "creado",
        ]
        read_only_fields = ["creado"]

    def validate_obra(self, obra):
        """Solo se pueden agregar elementos a obras propias."""
        usuario = self.context["request"].user
        if obra.usuario_id != usuario.id:
            raise serializers.ValidationError("La obra no existe o no te pertenece.")
        return obra


class ObraSerializer(serializers.ModelSerializer):
    total_elementos = serializers.IntegerField(source="elementos.count", read_only=True)

    class Meta:
        model = Obra
        fields = [
            "id", "nombre", "direccion", "descripcion",
            "precio_hormigon_m3", "precio_moldaje_m2", "desperdicio_hormigon_pct",
            "total_elementos", "creado", "actualizado",
        ]
        read_only_fields = ["creado", "actualizado"]


class CalculoRapidoSerializer(serializers.Serializer):
    """Entrada del calculo rapido (sin guardar en base de datos)."""

    tipo = serializers.ChoiceField(choices=Elemento.Tipo.choices)
    largo = serializers.DecimalField(max_digits=8, decimal_places=3, min_value=Decimal("0.001"))
    ancho = serializers.DecimalField(max_digits=8, decimal_places=3, min_value=Decimal("0.001"))
    alto = serializers.DecimalField(max_digits=8, decimal_places=3, min_value=Decimal("0.001"))
    cantidad = serializers.IntegerField(min_value=1, default=1)

    def calcular(self):
        d = self.validated_data
        args = (d["tipo"], d["largo"], d["ancho"], d["alto"], d["cantidad"])
        return {
            **{k: str(v) if isinstance(v, Decimal) else v for k, v in d.items()},
            "volumen_m3": str(calculos.calcular_volumen(*args)),
            "moldaje_m2": str(calculos.calcular_moldaje(*args)),
        }


class CalculoResultadoSerializer(serializers.Serializer):
    tipo = serializers.CharField()
    largo = serializers.CharField()
    ancho = serializers.CharField()
    alto = serializers.CharField()
    cantidad = serializers.IntegerField()
    volumen_m3 = serializers.CharField()
    moldaje_m2 = serializers.CharField()


class ElementoLoteSerializer(serializers.ModelSerializer):
    """Elemento dentro de una carga en lote (la obra viene de la URL)."""

    class Meta:
        model = Elemento
        fields = ["tipo", "codigo", "piso", "largo", "ancho", "alto", "cantidad"]


class LoteSerializer(serializers.Serializer):
    elementos = ElementoLoteSerializer(many=True, allow_empty=False, max_length=50)
