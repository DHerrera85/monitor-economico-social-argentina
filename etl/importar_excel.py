import json
import math
from pathlib import Path
from datetime import date, datetime, timezone

from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string

ROOT = Path(__file__).resolve().parents[1]
ENTRADA = ROOT / "data/raw/actividad.xlsx"
SALIDA = ROOT / "data/processed/actividad.json"

SECTORES = """
agricultura pesca mineria industria electricidad
construccion comercio hoteles transporte finanzas
inmobiliarias administracion_publica ensenanza salud
otros_servicios
""".split()

UCII = """
nivel_general alimentos tabaco textiles papel
edicion petroleo quimicos caucho minerales_no_metalicos
metalicas_basicas automotriz metalmecanica
""".split()

INDICES = ["original", "desestacionalizada", "tendencia_ciclo"]

CONFIG = [
    (
        "emae", "EMAE", "A", 3, "A",
        [
            "original", "variacion_interanual",
            "desestacionalizada", "variacion_mensual",
            "tendencia_ciclo", "variacion_tendencia"
        ]
    ),
    ("emae_sectorial", "EMAE SECTORIAL", "R", 4, "J", SECTORES),
    ("ipi_manufacturero", "IPI MANUFACTURERO", "F", 4, "AA", INDICES),
    ("ipi_minero", "IPI MINERO", "A", 4, "AF", INDICES),
    ("ucii", "UCII", "A", 4, "AK", UCII),
    ("isac", "ISAC", "A", 4, "AZ", INDICES)
]


def leer_bloque(hoja, columna, fila_inicio, campos, indicador, fuente):

    inicio = column_index_from_string(columna)
    registros = {}

    for fila in hoja.iter_rows(
        min_row=fila_inicio,
        min_col=inicio,
        max_col=inicio + len(campos),
        values_only=True
    ):
        fecha = fila[0]

        if not isinstance(fecha, date):
            continue

        valores = fila[1:]

        if not all(
            type(v) in (int, float) and math.isfinite(v)
            for v in valores
        ):
            continue

        periodo = fecha.strftime("%Y-%m-01")

        if periodo in registros:
            raise ValueError(f"Periodo duplicado: {indicador} {periodo}")

        registro = {
            "periodo": periodo,
            "fuente": fuente
        }

        for campo, valor in zip(campos, valores):
            if indicador == "ucii" or campo.startswith("variacion_"):
                valor *= 100

            registro[campo] = round(valor, 8)

        registros[periodo] = registro

    return registros


def validar(indicador, datos):

    if not datos:
        raise ValueError(f"Sin datos: {indicador}")

    fechas = [date.fromisoformat(d["periodo"]) for d in datos]

    for anterior, actual in zip(fechas, fechas[1:]):
        diferencia = (
            (actual.year - anterior.year) * 12
            + actual.month - anterior.month
        )

        if diferencia != 1:
            raise ValueError(f"Falta un mes en {indicador}: {actual}")

    if fechas[-1] < date(2026, 10, 1):
        raise ValueError(
            f"{indicador}: datos anteriores a octubre de 2026"
        )


def main():

    wb = load_workbook(ENTRADA, read_only=True, data_only=True)

    resultado = {
        "schema_version": 1,
        "fuente_primaria": "INDEC",
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "indicadores": {}
    }

    try:

        for indicador, nombre, columna, cabecera, manual, campos in CONFIG:

            respaldo = leer_bloque(
                wb["CARGA \u00b7 MANUAL"],
                manual, 4, campos, indicador, "carga_manual"
            )

            principal = leer_bloque(
                wb["DATOS \u00b7 " + nombre],
                columna, cabecera + 1, campos,
                indicador, "monitor_consolidado"
            )

            combinado = {**respaldo, **principal}
            datos = [combinado[k] for k in sorted(combinado)]

            validar(indicador, datos)

            unidades = {
                campo: (
                    "porcentaje"
                    if indicador == "ucii" or campo.startswith("variacion_")
                    else "indice"
                )
                for campo in campos
            }

            resultado["indicadores"][indicador] = {
                "nombre": nombre,
                "frecuencia": "mensual",
                "unidades": unidades,
                "ultimo_periodo": datos[-1]["periodo"],
                "registros": datos
            }

            print(
                f"OK | {nombre:20} | "
                f"{len(datos)} meses | "
                f"{datos[-1]['periodo']}"
            )

    finally:
        wb.close()

    if SALIDA.exists():
        anterior = json.loads(SALIDA.read_text(encoding="utf-8"))

        for clave in ("supermercados", "autoservicios", "supermercados_catamarca"):
            previo = anterior["indicadores"].get(clave)
            if previo is not None:
                resultado["indicadores"].setdefault(clave, previo)


        for clave, indicador in resultado["indicadores"].items():
            previo = anterior["indicadores"].get(clave)

            if previo and indicador["ultimo_periodo"] < previo["ultimo_periodo"]:
                raise ValueError(f"Retroceso de datos: {clave}")

        for clave, indicador in anterior["indicadores"].items():
            resultado["indicadores"].setdefault(clave, indicador)

    SALIDA.parent.mkdir(parents=True, exist_ok=True)

    temporal = SALIDA.with_suffix(".tmp")

    temporal.write_text(
        json.dumps(
            resultado,
            ensure_ascii=False,
            indent=2,
            allow_nan=False
        ),
        encoding="utf-8"
    )

    temporal.replace(SALIDA)

    print("\nJSON GENERADO CORRECTAMENTE")
    print(SALIDA)


if __name__ == "__main__":
    main()
