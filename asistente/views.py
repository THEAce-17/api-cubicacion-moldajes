from drf_spectacular.utils import OpenApiTypes, extend_schema, inline_serializer
from rest_framework import permissions, serializers, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import servicio
from .proveedores.base import ErrorProveedor
from .proveedores.fabrica import obtener_proveedor
from .seguridad import EntradaInvalida, limpiar_texto, validar_imagen


class InterpretarEntrada(serializers.Serializer):
    texto = serializers.CharField(required=False, allow_blank=True, max_length=4000)
    imagen = serializers.ImageField(required=False)


class InterpretarView(APIView):
    """
    Interpreta una descripción en lenguaje natural (y/o la foto de un plano) y devuelve
    una PROPUESTA de elementos. No guarda nada: el usuario revisa y confirma con
    POST /api/obras/{id}/elementos-lote/.
    """

    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "asistente"

    @extend_schema(
        request={"multipart/form-data": InterpretarEntrada, "application/json": InterpretarEntrada},
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request):
        entrada = InterpretarEntrada(data=request.data)
        entrada.is_valid(raise_exception=True)
        try:
            texto = limpiar_texto(entrada.validated_data.get("texto"))
            imagen = validar_imagen(entrada.validated_data.get("imagen"))
        except EntradaInvalida as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        if not texto and imagen is None:
            return Response({"detail": "Escribe una descripción o sube una imagen."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            resultado = servicio.interpretar(request.user, texto, imagen)
        except servicio.LimiteAlcanzado as e:
            return Response({"detail": str(e)}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        except ErrorProveedor as e:
            codigo = status.HTTP_503_SERVICE_UNAVAILABLE if e.reintentable else status.HTTP_502_BAD_GATEWAY
            return Response({"detail": str(e)}, status=codigo)

        return Response({
            "proveedor": resultado.proveedor,
            "modelo": resultado.modelo,
            **resultado.propuesta.model_dump(),
        })


class EstadoView(APIView):
    """Indica qué proveedor está activo y si acepta imágenes (para adaptar la interfaz)."""

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses=inline_serializer("EstadoAsistente", {
        "proveedor": serializers.CharField(), "modelo": serializers.CharField(),
        "acepta_imagenes": serializers.BooleanField(),
    }))
    def get(self, request):
        try:
            p = obtener_proveedor()
        except ErrorProveedor as e:
            return Response({"detail": str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response({"proveedor": p.nombre, "modelo": getattr(p, "modelo", ""), "acepta_imagenes": p.acepta_imagenes})
