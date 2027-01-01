import unittest
import json
import math
from pathlib import Path
from datetime import date

ROOT = Path(__file__).resolve().parents[1]

class TestDatos(unittest.TestCase):

    def setUp(self):
        archivo = ROOT / "data/processed/actividad.json"
        self.base = json.loads(archivo.read_text(encoding="utf-8"))
        self.indicadores = self.base["indicadores"]

    def test_nueve_indicadores(self):
        self.assertTrue({
            "emae", "emae_sectorial", "ipi_minero",
            "ipi_manufacturero", "ucii", "isac",
            "supermercados", "autoservicios", "supermercados_catamarca"
        }.issubset(self.indicadores))

    def test_integridad(self):

        for clave, indicador in self.indicadores.items():

            registros = indicador["registros"]
            campos = indicador["unidades"]

            self.assertTrue(registros)
            self.assertEqual(
                indicador["ultimo_periodo"],
                registros[-1]["periodo"]
            )

            anterior = None

            for r in registros:

                actual = date.fromisoformat(r["periodo"])

                self.assertEqual(actual.day, 1)

                if anterior:
                    meses = (
                        (actual.year-anterior.year)*12
                        + actual.month-anterior.month
                    )

                    self.assertEqual(meses, 1, clave)

                anterior = actual

                for campo in campos:
                    if clave.startswith("transferencias_") and r[campo] is None:
                        self.assertNotIn(campo, ("transferencias_nominales", "acumulado_nominal"))
                    else:
                        self.assertTrue(math.isfinite(r[campo]))

                    if clave == "ucii":
                        self.assertTrue(0 <= r[campo] <= 100)

    def test_deflactor_catamarca(self):

        registros = self.indicadores[
            "supermercados_catamarca"
        ]["registros"]

        for i, r in enumerate(registros):

            real = r["ventas_nominales"] / (
                r["deflactor_implicito"] / 100
            )

            self.assertAlmostEqual(r["original"], real, places=6)

            if i >= 12:
                anterior = registros[i - 12]

                variacion = (
                    real / anterior["original"] - 1
                ) * 100

                self.assertAlmostEqual(
                    r["variacion_interanual"],
                    variacion,
                    places=6
                )

    def test_control_octubre_2026(self):

        controles = [
            ("emae", "variacion_interanual", -1.842470356),
            ("ucii", "nivel_general", 59.3),
            ("isac", "original", 163.0900725),
            ("supermercados", "variacion_interanual", -2.15465548),
            ("autoservicios", "variacion_interanual", -4.94849362)
        ]

        for clave, campo, esperado in controles:

            r = self.indicadores[clave]["registros"][-1]

            if r["periodo"] == "2026-10-01":
                self.assertAlmostEqual(r[campo], esperado, places=4)


if __name__ == "__main__":
    unittest.main()
