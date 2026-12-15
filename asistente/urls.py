from django.urls import path

from .views import EstadoView, InterpretarView

urlpatterns = [
    path("interpretar/", InterpretarView.as_view(), name="asistente-interpretar"),
    path("estado/", EstadoView.as_view(), name="asistente-estado"),
]
