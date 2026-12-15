from decimal import Decimal

from django.test import SimpleTestCase

from cubicacion.calculos import calcular_moldaje, calcular_volumen


class CalculosTests(SimpleTestCase):
    """Valores verificados a mano, como se cubica en obra."""

    def test_losa(self):
        # 5 x 4 m, espesor 15 cm
        self.assertEqual(calcular_volumen("losa", 5, 4, "0.15"), Decimal("3.000"))
        # fondo 20 m2 + bordes 2*(5+4)*0.15 = 2.7 m2
        self.assertEqual(calcular_moldaje("losa", 5, 4, "0.15"), Decimal("22.700"))

    def test_muro(self):
        # 6 m de largo, 20 cm de espesor, 2.4 m de alto
        self.assertEqual(calcular_volumen("muro", 6, "0.2", "2.4"), Decimal("2.880"))
        # 2 caras 28.8 m2 + 2 cabezas 0.96 m2
        self.assertEqual(calcular_moldaje("muro", 6, "0.2", "2.4"), Decimal("29.760"))

    def test_pilar_con_cantidad(self):
        # 4 pilares de 30x30 cm y 2.5 m de alto
        self.assertEqual(calcular_volumen("pilar", "0.3", "0.3", "2.5", 4), Decimal("0.900"))
        self.assertEqual(calcular_moldaje("pilar", "0.3", "0.3", "2.5", 4), Decimal("12.000"))

    def test_viga(self):
        # luz 4 m, base 20 cm, peralte 50 cm
        self.assertEqual(calcular_volumen("viga", 4, "0.2", "0.5"), Decimal("0.400"))
        # fondo 0.8 m2 + 2 costados 4.0 m2
        self.assertEqual(calcular_moldaje("viga", 4, "0.2", "0.5"), Decimal("4.800"))

    def test_fundacion(self):
        self.assertEqual(calcular_volumen("fundacion", "1.2", "1.2", "0.6"), Decimal("0.864"))
        self.assertEqual(calcular_moldaje("fundacion", "1.2", "1.2", "0.6"), Decimal("2.880"))

    def test_tipo_invalido(self):
        with self.assertRaises(ValueError):
            calcular_volumen("escalera", 1, 1, 1)

    def test_medida_cero_o_negativa(self):
        with self.assertRaises(ValueError):
            calcular_moldaje("losa", 0, 4, "0.15")
        with self.assertRaises(ValueError):
            calcular_volumen("muro", 6, "-0.2", "2.4")

    def test_cantidad_invalida(self):
        with self.assertRaises(ValueError):
            calcular_volumen("pilar", 1, 1, 1, 0)
