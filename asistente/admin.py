from django.contrib import admin

from .models import ConsultaIA


@admin.register(ConsultaIA)
class ConsultaIAAdmin(admin.ModelAdmin):
    list_display = ["creado", "usuario", "proveedor", "modelo", "estado", "con_imagen",
                    "elementos_propuestos", "tokens_entrada", "tokens_salida", "latencia_ms"]
    list_filter = ["proveedor", "estado", "con_imagen"]
    readonly_fields = [f.name for f in ConsultaIA._meta.fields]

    def has_add_permission(self, request):
        return False  # registro de auditoría: solo lectura

    def has_change_permission(self, request, obj=None):
        return False
