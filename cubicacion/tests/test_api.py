from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from cubicacion.models import Elemento, Obra

User = get_user_model()


class AutenticacionTests(APITestCase):
    def test_registro_y_token(self):
        r = self.client.post(reverse("registro"), {
            "username": "maestro", "email": "m@obra.cl", "password": "Moldaje.2026!",
        })
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", r.data)

        r = self.client.post(reverse("token"), {"username": "maestro", "password": "Moldaje.2026!"})
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertIn("access", r.data)
        self.assertIn("refresh", r.data)

    def test_obras_requiere_autenticacion(self):
        r = self.client.get("/api/obras/")
        self.assertEqual(r.status_code, status.HTTP_401_UNAUTHORIZED)


class ObrasYElementosTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("jairo", password="Moldaje.2026!")
        self.otro = User.objects.create_user("otro", password="Moldaje.2026!")
        self.client.force_authenticate(self.user)

    def crear_obra(self, **extra):
        datos = {"nombre": "Edificio Temuco", "precio_hormigon_m3": 100000, "precio_moldaje_m2": 10000,
                 "desperdicio_hormigon_pct": "10"}
        datos.update(extra)
        return self.client.post("/api/obras/", datos)

    def test_crear_obra_asigna_usuario(self):
        r = self.crear_obra()
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Obra.objects.get(pk=r.data["id"]).usuario, self.user)

    def test_no_ve_obras_de_otros(self):
        Obra.objects.create(usuario=self.otro, nombre="Obra ajena")
        self.crear_obra()
        r = self.client.get("/api/obras/")
        self.assertEqual(r.data["count"], 1)
        self.assertEqual(r.data["results"][0]["nombre"], "Edificio Temuco")

    def test_no_puede_agregar_elementos_a_obra_ajena(self):
        ajena = Obra.objects.create(usuario=self.otro, nombre="Obra ajena")
        r = self.client.post("/api/elementos/", {
            "obra": ajena.id, "tipo": "losa", "codigo": "L-1",
            "largo": 5, "ancho": 4, "alto": "0.15",
        })
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)

    def test_elemento_calcula_volumen_y_moldaje(self):
        obra_id = self.crear_obra().data["id"]
        r = self.client.post("/api/elementos/", {
            "obra": obra_id, "tipo": "muro", "codigo": "M-1",
            "largo": 6, "ancho": "0.2", "alto": "2.4",
        })
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r.data["volumen_m3"], "2.880")
        self.assertEqual(r.data["moldaje_m2"], "29.760")

    def test_medida_negativa_rechazada(self):
        obra_id = self.crear_obra().data["id"]
        r = self.client.post("/api/elementos/", {
            "obra": obra_id, "tipo": "muro", "codigo": "M-1",
            "largo": -6, "ancho": "0.2", "alto": "2.4",
        })
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)

    def test_filtrar_elementos_por_tipo(self):
        obra = Obra.objects.create(usuario=self.user, nombre="Casa")
        Elemento.objects.create(obra=obra, tipo="losa", codigo="L-1", largo=5, ancho=4, alto="0.15")
        Elemento.objects.create(obra=obra, tipo="muro", codigo="M-1", largo=6, ancho="0.2", alto="2.4")
        r = self.client.get("/api/elementos/?tipo=muro")
        self.assertEqual(r.data["count"], 1)

    def test_resumen_y_presupuesto(self):
        obra_id = self.crear_obra().data["id"]
        obra = Obra.objects.get(pk=obra_id)
        # Losa: 3.000 m3 / 22.700 m2 ; Muro: 2.880 m3 / 29.760 m2
        Elemento.objects.create(obra=obra, tipo="losa", codigo="L-1", largo=5, ancho=4, alto="0.15")
        Elemento.objects.create(obra=obra, tipo="muro", codigo="M-1", largo=6, ancho="0.2", alto="2.4")

        r = self.client.get(f"/api/obras/{obra_id}/resumen/")
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.data["totales"]["volumen_m3"], "5.880")
        self.assertEqual(r.data["totales"]["volumen_con_desperdicio_m3"], "6.468")
        self.assertEqual(r.data["totales"]["moldaje_m2"], "52.460")
        # 6.468 * 100.000 = 646.800 ; 52.46 * 10.000 = 524.600
        self.assertEqual(r.data["presupuesto_clp"]["hormigon"], 646800)
        self.assertEqual(r.data["presupuesto_clp"]["moldaje"], 524600)
        self.assertEqual(r.data["presupuesto_clp"]["total"], 1171400)


class CalculoRapidoTests(APITestCase):
    def test_calculo_sin_cuenta(self):
        r = self.client.post("/api/calcular/", {"tipo": "pilar", "largo": "0.3", "ancho": "0.3",
                                                "alto": "2.5", "cantidad": 4})
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.data["volumen_m3"], "0.900")
        self.assertEqual(r.data["moldaje_m2"], "12.000")

    def test_calculo_tipo_invalido(self):
        r = self.client.post("/api/calcular/", {"tipo": "escalera", "largo": 1, "ancho": 1, "alto": 1})
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
