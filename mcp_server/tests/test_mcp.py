import asyncio
import json
import unittest

import httpx2 as httpx
from mcp.server.mcpserver.exceptions import ToolError

from mcp_server.cliente_api import ClienteAPI
from mcp_server.servidor import crear_servidor


class APIFalsa:
    """Simula la API REST para probar el servidor MCP sin red."""

    def __init__(self):
        self.llamadas = []
        self.tokens_validos = {"ACCESS-1"}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        ruta, metodo = request.url.path, request.method
        self.llamadas.append((metodo, ruta))
        if ruta.endswith("/auth/token/"):
            cuerpo = json.loads(request.content)
            if cuerpo == {"username": "demo", "password": "demo12345"}:
                return httpx.Response(200, json={"access": "ACCESS-1", "refresh": "R"})
            return httpx.Response(401, json={"detail": "No active account"})
        if ruta.endswith("/auth/token/refresh/"):
            self.tokens_validos.add("ACCESS-2")
            return httpx.Response(200, json={"access": "ACCESS-2"})
        if ruta.endswith("/calcular/"):
            return httpx.Response(200, json={"volumen_m3": "2.880", "moldaje_m2": "29.760"})
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        if token not in self.tokens_validos:
            return httpx.Response(401, json={"detail": "token"})
        if ruta.endswith("/obras/"):
            return httpx.Response(200, json={"count": 1, "results": [
                {"id": 1, "nombre": "Casa demo", "direccion": "Temuco", "total_elementos": 6, "precio_hormigon_m3": "1"}]})
        if ruta.endswith("/elementos-lote/"):
            elementos = json.loads(request.content)["elementos"]
            return httpx.Response(201, json=[{"id": i + 10, **e} for i, e in enumerate(elementos)])
        if ruta.endswith("/obras/99/resumen/"):
            return httpx.Response(404, json={"detail": "No encontrado."})
        return httpx.Response(404, json={"detail": "?"})


def llamar(servidor, herramienta, argumentos=None):
    resultado = asyncio.run(servidor.call_tool(herramienta, argumentos or {}))
    return json.loads(resultado.content[0].text)


class ServidorMCPTests(unittest.TestCase):
    def setUp(self):
        self.api = APIFalsa()
        cliente = ClienteAPI("https://api.test/api", "demo", "demo12345", transport=httpx.MockTransport(self.api))
        self.servidor = crear_servidor(cliente)

    def test_herramientas_y_anotaciones(self):
        herramientas = {t.name: t for t in asyncio.run(self.servidor.list_tools())}
        self.assertEqual(set(herramientas), {"listar_obras", "resumen_obra", "calcular_elemento",
                                             "interpretar_descripcion", "crear_obra", "agregar_elementos"})
        for nombre in ("listar_obras", "resumen_obra", "calcular_elemento", "interpretar_descripcion"):
            self.assertTrue(herramientas[nombre].annotations.read_only_hint, nombre)
        self.assertFalse(herramientas["agregar_elementos"].annotations.read_only_hint)
        self.assertFalse(herramientas["agregar_elementos"].annotations.destructive_hint)
        self.assertIn("confirm", herramientas["agregar_elementos"].description)

    def test_listar_obras_inicia_sesion(self):
        datos = llamar(self.servidor, "listar_obras")
        self.assertEqual(datos["obras"][0]["nombre"], "Casa demo")
        self.assertEqual(self.api.llamadas[0], ("POST", "/api/auth/token/"))

    def test_renueva_token_vencido(self):
        llamar(self.servidor, "listar_obras")
        self.api.tokens_validos = set()  # el access actual vence
        datos = llamar(self.servidor, "listar_obras")
        self.assertIn("obras", datos)
        self.assertIn(("POST", "/api/auth/token/refresh/"), self.api.llamadas)

    def test_calcular_es_publico(self):
        self.assertEqual(llamar(self.servidor, "calcular_elemento",
                                {"tipo": "muro", "largo": 6, "ancho": 0.2, "alto": 2.4})["moldaje_m2"], "29.760")

    def test_agregar_elementos_valida_entrada(self):
        el = {"tipo": "muro", "codigo": "M-1", "largo": 6, "ancho": 0.2, "alto": 2.4}
        self.assertEqual(llamar(self.servidor, "agregar_elementos", {"obra_id": 1, "elementos": [el]})["creados"], 1)
        self.assertIn("error", llamar(self.servidor, "agregar_elementos", {"obra_id": 1, "elementos": []}))
        llamadas_antes = len(self.api.llamadas)
        with self.assertRaises(ToolError):  # Pydantic rechaza la medida antes de llamar a la API
            asyncio.run(self.servidor.call_tool("agregar_elementos", {"obra_id": 1, "elementos": [{**el, "largo": -1}]}))
        self.assertEqual(len(self.api.llamadas), llamadas_antes)

    def test_errores_de_la_api_se_informan(self):
        self.assertIn("404", llamar(self.servidor, "resumen_obra", {"obra_id": 99})["error"])
        malo = crear_servidor(ClienteAPI("https://api.test/api", "x", "y", transport=httpx.MockTransport(self.api)))
        self.assertIn("iniciar sesión", llamar(malo, "listar_obras")["error"])
