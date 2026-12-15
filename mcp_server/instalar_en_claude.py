"""
Registra el servidor MCP en Claude Desktop (Windows, macOS o Linux).
Hace una copia de seguridad del archivo de configuración y solo agrega/actualiza la entrada
"cubicacion-moldajes", sin tocar otros servidores que tengas configurados.
"""

from __future__ import annotations

import getpass
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

NOMBRE = "cubicacion-moldajes"
RAIZ = Path(__file__).resolve().parent.parent


def ruta_config() -> Path:
    if sys.platform == "win32":
        return Path(os.environ["APPDATA"]) / "Claude" / "claude_desktop_config.json"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"
    return Path.home() / ".config" / "Claude" / "claude_desktop_config.json"


def preguntar(texto: str, defecto: str, secreto: bool = False) -> str:
    leer = getpass.getpass if secreto else input
    valor = leer(f"{texto} [{'(oculto)' if secreto else defecto}]: ").strip()
    return valor or defecto


def main() -> None:
    print("Configurar el servidor MCP de cubicacion en Claude Desktop\n")
    url = preguntar("URL de la API", "https://api-cubicacion-moldajes.onrender.com/api")
    usuario = preguntar("Usuario de la API", "demo")
    clave = preguntar("Clave del usuario", "demo12345", secreto=True)

    config_path = ruta_config()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config = {}
    if config_path.exists():
        respaldo = config_path.with_name(f"claude_desktop_config.respaldo-{datetime.now():%Y%m%d-%H%M%S}.json")
        shutil.copy2(config_path, respaldo)
        print(f"Respaldo creado: {respaldo}")
        try:
            config = json.loads(config_path.read_text(encoding="utf-8") or "{}")
        except json.JSONDecodeError:
            sys.exit("El archivo de configuración actual no es JSON válido; revísalo antes de continuar.")

    config.setdefault("mcpServers", {})[NOMBRE] = {
        "command": sys.executable,
        "args": ["-m", "mcp_server.servidor"],
        "env": {
            "PYTHONPATH": str(RAIZ),
            "CUBICACION_API_URL": url,
            "CUBICACION_USUARIO": usuario,
            "CUBICACION_CLAVE": clave,
        },
    }
    config_path.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nListo: servidor '{NOMBRE}' registrado en {config_path}")
    print("Cierra Claude Desktop por completo (también desde la bandeja del sistema) y vuelve a abrirlo.")


if __name__ == "__main__":
    main()
