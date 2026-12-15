from django.contrib import admin

from .models import Elemento, Obra


class ElementoInline(admin.TabularInline):
    model = Elemento
    extra = 0


@admin.register(Obra)
class ObraAdmin(admin.ModelAdmin):
    list_display = ["nombre", "usuario", "direccion", "creado"]
    search_fields = ["nombre", "direccion"]
    inlines = [ElementoInline]


@admin.register(Elemento)
class ElementoAdmin(admin.ModelAdmin):
    list_display = ["codigo", "tipo", "obra", "piso", "largo", "ancho", "alto", "cantidad"]
    list_filter = ["tipo", "obra"]
    search_fields = ["codigo"]
