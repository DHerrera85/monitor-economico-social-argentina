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

    def test_seis_indicadores(self):
        self.assertTrue({
            "emae", "emae_sectorial", "ipi_minero",
            "ipi_manufacturero", "ucii", "isac"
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
                    self.assertTrue(math.isfinite(r[campo]))

                    if clave == "ucii":
                        self.assertTrue(0 <= r[campo] <= 100)

    def test_control_octubre_2026(self):

        controles = [
            ("emae", "variacion_interanual", -1.842470356),
            ("ucii", "nivel_general", 59.3),
            ("isac", "original", 163.0900725)
        ]

        for clave, campo, esperado in controles:

            r = self.indicadores[clave]["registros"][-1]

            if r["periodo"] == "2026-10-01":
                self.assertAlmostEqual(r[campo], esperado, places=4)


if __name__ == "__main__":
    unittest.main()
