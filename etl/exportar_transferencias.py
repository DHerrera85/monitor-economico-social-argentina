import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import psycopg
from importar_excel import validar

parser = argparse.ArgumentParser()
parser.add_argument("--aplicar", action="store_true")
args = parser.parse_args()

salida = Path(__file__).resolve().parents[1] / "data/processed/actividad.json"
base = json.loads(salida.read_text(encoding="utf-8"))

unidades = {
    "original": "millones_pesos",
    "transferencias_nominales": "millones_pesos",
    "variacion_interanual": "porcentaje",
    "variacion_mensual": "porcentaje",
    "variacion_nominal_interanual": "porcentaje",
    "variacion_acumulada": "porcentaje",
    "acumulado_nominal": "millones_pesos",
    "acumulado_real": "millones_pesos"
}

def numero(v):
    return None if v is None else round(float(v), 8)

with psycopg.connect(
    host="localhost", port=5432,
    dbname="monitor_economico", user="monitor_app"
) as conn:
    for jurisdiccion in ("Nacion", "Catamarca"):
        clave = "transferencias_" + jurisdiccion.lower()

        filas = conn.execute("""
            SELECT periodo, real_dic2016, nominal, real_ia,
                   real_im, nominal_ia, real_acumulada,
                   acumulado_nominal, acumulado_real
            FROM public.transferencias_automaticas_indicadores
            WHERE jurisdiccion = %s
            ORDER BY periodo
        """, (jurisdiccion,)).fetchall()

        registros = []
        for periodo, *valores in filas:
            fuente = (
                "transferencias_dnap"
                if jurisdiccion == "Catamarca" and periodo.year >= 2026
                or periodo.year >= 2027
                else "transferencias_historicas"
            )

            registros.append({
                "periodo": periodo.isoformat(),
                "fuente": fuente,
                **dict(zip(unidades, map(numero, valores)))
            })

        validar(clave, registros)

        previo = base["indicadores"].get(clave, {})
        if not {r["periodo"] for r in previo.get("registros", [])}.issubset(
            {r["periodo"] for r in registros}
        ):
            raise ValueError(f"Retroceso de datos: {clave}")

        base["indicadores"][clave] = {
            "nombre": "Transferencias Automaticas - " + jurisdiccion,
            "frecuencia": "mensual",
            "unidades": unidades,
            "ultimo_periodo": registros[-1]["periodo"],
            "registros": registros
        }

        print(f"OK: {clave}: {len(registros)} meses")

if args.aplicar:
    base["generado_utc"] = datetime.now(timezone.utc).isoformat()
    temporal = salida.with_suffix(".tmp")
    temporal.write_text(
        json.dumps(base, ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8"
    )
    temporal.replace(salida)
    print("OK: JSON actualizado.")
else:
    print("OK: validacion sin modificar JSON.")
