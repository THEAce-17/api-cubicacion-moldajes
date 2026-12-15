from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from cubicacion.models import Elemento, Obra

User = get_user_model()

ELEMENTOS_DEMO = [
    # tipo, codigo, piso, largo, ancho, alto, cantidad
    ("fundacion", "F-1", "Fundaciones", "1.2", "1.2", "0.6", 8),
    ("pilar", "P-1", "Piso 1", "0.3", "0.3", "2.5", 8),
    ("muro", "M-1 eje A", "Piso 1", "8.0", "0.2", "2.4", 2),
    ("muro", "M-2 eje 1", "Piso 1", "6.0", "0.2", "2.4", 2),
    ("viga", "V-1", "Piso 1", "4.0", "0.2", "0.5", 6),
    ("losa", "L-1", "Piso 1", "8.0", "6.0", "0.15", 1),
]


class Command(BaseCommand):
    help = "Crea un usuario 'demo' (clave: demo12345) con una obra de ejemplo."

    def handle(self, *args, **options):
        user, creado = User.objects.get_or_create(username="demo", defaults={"email": "demo@ejemplo.cl"})
        if creado:
            user.set_password("demo12345")
            user.save()

        obra, obra_creada = Obra.objects.get_or_create(
            usuario=user,
            nombre="Casa demo 2 pisos",
            defaults={
                "direccion": "Temuco, Araucania",
                "precio_hormigon_m3": 115000,
                "precio_moldaje_m2": 12000,
                "desperdicio_hormigon_pct": 5,
            },
        )
        if obra_creada:
            for tipo, codigo, piso, l, a, h, n in ELEMENTOS_DEMO:
                Elemento.objects.create(obra=obra, tipo=tipo, codigo=codigo, piso=piso,
                                        largo=l, ancho=a, alto=h, cantidad=n)
            self.stdout.write(self.style.SUCCESS("Datos demo creados. Usuario: demo / Clave: demo12345"))
        else:
            self.stdout.write("Los datos demo ya existian. Usuario: demo / Clave: demo12345")
