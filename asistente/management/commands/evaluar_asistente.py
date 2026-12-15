from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from asistente.evals.evaluador import evaluar
from asistente.proveedores.base import ErrorProveedor
from asistente.proveedores.fabrica import obtener_proveedor
from asistente.proveedores.reglas import ProveedorReglas


class Command(BaseCommand):
    help = "Evalúa el asistente con los casos de obra de asistente/evals/casos.json."

    def add_arguments(self, parser):
        parser.add_argument("--proveedor", choices=["configurado", "reglas"], default="configurado",
                            help="'configurado' usa LLM_PROVIDER del .env; 'reglas' usa el intérprete local.")
        parser.add_argument("--salida", help="Ruta de un archivo .md donde guardar el reporte.")
        parser.add_argument("--minimo", type=float, default=0.0, help="Exactitud mínima (0-1); falla si no se alcanza.")

    def handle(self, *args, **opts):
        try:
            proveedor = ProveedorReglas() if opts["proveedor"] == "reglas" else obtener_proveedor()
        except ErrorProveedor as e:
            raise CommandError(str(e)) from e
        self.stdout.write(f"Evaluando con {proveedor.nombre} ({getattr(proveedor, 'modelo', '?')})...")
        reporte = evaluar(proveedor)
        texto = reporte.a_markdown()
        self.stdout.write(texto)
        if opts["salida"]:
            Path(opts["salida"]).write_text(texto, encoding="utf-8")
            self.stdout.write(self.style.SUCCESS(f"Reporte guardado en {opts['salida']}"))
        if reporte.exactitud < opts["minimo"]:
            raise CommandError(f"Exactitud {reporte.exactitud:.0%} bajo el mínimo {opts['minimo']:.0%}")
