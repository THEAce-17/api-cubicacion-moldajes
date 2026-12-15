from decimal import ROUND_HALF_UP, Decimal

from drf_spectacular.utils import extend_schema
from django.db import transaction
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Elemento, Obra
from .serializers import (
    CalculoRapidoSerializer,
    CalculoResultadoSerializer,
    ElementoSerializer,
    LoteSerializer,
    ObraSerializer,
    RegistroSerializer,
)


class RegistroView(generics.CreateAPIView):
    """Crea una cuenta nueva. Luego obten tu token en /api/auth/token/."""

    serializer_class = RegistroSerializer
    permission_classes = [permissions.AllowAny]


class ObraViewSet(viewsets.ModelViewSet):
    """CRUD de obras. Cada usuario ve y modifica solo sus propias obras."""

    serializer_class = ObraSerializer
    search_fields = ["nombre", "direccion"]
    ordering_fields = ["nombre", "creado"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # generacion de documentacion
            return Obra.objects.none()
        return Obra.objects.filter(usuario=self.request.user).prefetch_related("elementos")

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)

    @extend_schema(responses={200: dict})
    @action(detail=True, methods=["get"])
    def resumen(self, request, pk=None):
        """Totales de hormigon y moldaje por tipo de elemento, mas el presupuesto estimado."""
        obra = self.get_object()
        por_tipo = {}
        vol_total = Decimal("0")
        mol_total = Decimal("0")

        for el in obra.elementos.all():
            fila = por_tipo.setdefault(
                el.tipo, {"tipo": el.tipo, "cantidad": 0, "volumen_m3": Decimal("0"), "moldaje_m2": Decimal("0")}
            )
            fila["cantidad"] += el.cantidad
            fila["volumen_m3"] += el.volumen_m3
            fila["moldaje_m2"] += el.moldaje_m2
            vol_total += el.volumen_m3
            mol_total += el.moldaje_m2

        factor = 1 + obra.desperdicio_hormigon_pct / Decimal("100")
        vol_con_desperdicio = (vol_total * factor).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
        costo_hormigon = (vol_con_desperdicio * obra.precio_hormigon_m3).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        costo_moldaje = (mol_total * obra.precio_moldaje_m2).quantize(Decimal("1"), rounding=ROUND_HALF_UP)

        return Response({
            "obra": obra.nombre,
            "por_tipo": [
                {**f, "volumen_m3": str(f["volumen_m3"]), "moldaje_m2": str(f["moldaje_m2"])}
                for f in por_tipo.values()
            ],
            "totales": {
                "volumen_m3": str(vol_total),
                "desperdicio_pct": str(obra.desperdicio_hormigon_pct),
                "volumen_con_desperdicio_m3": str(vol_con_desperdicio),
                "moldaje_m2": str(mol_total),
            },
            "presupuesto_clp": {
                "hormigon": int(costo_hormigon),
                "moldaje": int(costo_moldaje),
                "total": int(costo_hormigon + costo_moldaje),
            },
        })


    @extend_schema(request=LoteSerializer, responses={201: ElementoSerializer(many=True)})
    @action(detail=True, methods=["post"], url_path="elementos-lote")
    def elementos_lote(self, request, pk=None):
        """Crea varios elementos a la vez en una transacción (todo o nada). Máximo 50.
        Es el paso de confirmación de las propuestas del asistente con IA."""
        obra = self.get_object()  # garantiza que la obra pertenece al usuario
        lote = LoteSerializer(data=request.data)
        lote.is_valid(raise_exception=True)
        with transaction.atomic():
            creados = [Elemento.objects.create(obra=obra, **datos) for datos in lote.validated_data["elementos"]]
        return Response(ElementoSerializer(creados, many=True, context={"request": request}).data, status=status.HTTP_201_CREATED)


class ElementoViewSet(viewsets.ModelViewSet):
    """CRUD de elementos (losas, muros, pilares, vigas, fundaciones) de tus obras."""

    serializer_class = ElementoSerializer
    filterset_fields = ["obra", "tipo", "piso"]
    search_fields = ["codigo"]
    ordering_fields = ["codigo", "tipo", "creado"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # generacion de documentacion
            return Elemento.objects.none()
        return Elemento.objects.filter(obra__usuario=self.request.user).select_related("obra")


class CalculoRapidoView(APIView):
    """Calcula volumen y moldaje de un elemento sin guardarlo. No requiere cuenta."""

    permission_classes = [permissions.AllowAny]

    @extend_schema(request=CalculoRapidoSerializer, responses=CalculoResultadoSerializer)
    def post(self, request):
        serializer = CalculoRapidoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.calcular(), status=status.HTTP_200_OK)
