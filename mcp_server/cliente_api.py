"""Cliente HTTP mínimo de la API de cubicación, con JWT y renovación automática del token."""

from __future__ import annotations

import os

import httpx2 as httpx


class ErrorAPI(Exception):
    pass


class ClienteAPI:
    def __init__(self, base_url: str, usuario: str, clave: str, transport: httpx.BaseTransport | None = None):
        self.base_url = base_url.rstrip("/")
        self.usuario, self.clave = usuario, clave
        self.http = httpx.Client(base_url=self.base_url, timeout=90.0, transport=transport)  # 90 s: Render gratis despierta lento
        self._access: str | None = None
        self._refresh: str | None = None

    @classmethod
    def desde_entorno(cls) -> "ClienteAPI":
        return cls(
            os.getenv("CUBICACION_API_URL", "https://api-cubicacion-moldajes.onrender.com/api"),
            os.getenv("CUBICACION_USUARIO", "demo"),
            os.getenv("CUBICACION_CLAVE", "demo12345"),
        )

    def _login(self) -> None:
        r = self.http.post("/auth/token/", json={"username": self.usuario, "password": self.clave})
        if r.status_code != 200:
            raise ErrorAPI("No se pudo iniciar sesión en la API: revisa CUBICACION_USUARIO y CUBICACION_CLAVE.")
        datos = r.json()
        self._access, self._refresh = datos["access"], datos["refresh"]

    def _renovar(self) -> bool:
        if not self._refresh:
            return False
        r = self.http.post("/auth/token/refresh/", json={"refresh": self._refresh})
        if r.status_code != 200:
            return False
        self._access = r.json()["access"]
        return True

    def pedir(self, metodo: str, ruta: str, *, json=None, autenticado: bool = True):
        if autenticado and not self._access:
            self._login()
        headers = {"Authorization": f"Bearer {self._access}"} if autenticado else {}
        r = self.http.request(metodo, ruta, json=json, headers=headers)
        if r.status_code == 401 and autenticado:
            if not self._renovar():
                self._login()
            r = self.http.request(metodo, ruta, json=json, headers={"Authorization": f"Bearer {self._access}"})
        if r.status_code >= 400:
            try:
                detalle = r.json()
            except ValueError:
                detalle = r.text[:200]
            raise ErrorAPI(f"La API respondió {r.status_code}: {detalle}")
        return r.json() if r.content else None
