from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import CalculoRapidoView, ElementoViewSet, ObraViewSet, RegistroView

router = DefaultRouter()
router.register("obras", ObraViewSet, basename="obra")
router.register("elementos", ElementoViewSet, basename="elemento")

urlpatterns = [
    path("auth/registro/", RegistroView.as_view(), name="registro"),
    path("auth/token/", TokenObtainPairView.as_view(), name="token"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("calcular/", CalculoRapidoView.as_view(), name="calcular"),
    path("", include(router.urls)),
]
