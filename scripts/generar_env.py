"""Crea el archivo .env a partir de .env.example con una SECRET_KEY aleatoria."""

import secrets
from pathlib import Path

raiz = Path(__file__).resolve().parent.parent
destino = raiz / ".env"

if destino.exists():
    print(".env ya existe, no se modifica.")
else:
    plantilla = (raiz / ".env.example").read_text(encoding="utf-8")
    clave = secrets.token_urlsafe(50)
    contenido = plantilla.replace("SECRET_KEY=cambia-esta-clave", f"SECRET_KEY={clave}")
    destino.write_text(contenido, encoding="utf-8")
    print(".env creado con una clave secreta nueva.")
