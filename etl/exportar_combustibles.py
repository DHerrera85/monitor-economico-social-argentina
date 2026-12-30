import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from importar_excel import validar

ROOT = Path(__file__).resolve().parents[1]
SALIDA = ROOT / "data/processed/actividad.json"

CONFIG = {
    "Naci\u00f3n": ("combustibles_nacion", "Combustibles - Naci\u00f3n"),
    "Catamarca": ("combustibles_catamarca", "Combustibles - Catamarca"),
}

UNIDADES = {
    "original": "m3",
    "variacion_interanual": "porcentaje",
    "variacion_mensual": "porcentaje",
    "acumulado_m3": "m3",
    "variacion_acumulada": "porcentaje",
}

parser = argparse.ArgumentParser()
parser.add_argument("--aplicar", action="store_true")
args = parser.parse_args()

base = json.loads(SALIDA.read_text(encoding="utf-8"))
grupos = {j: [] for j in CONFIG}

def numero(valor, factor=1):
    return None if valor is None else round(float(valor * factor), 8)

with psycopg.connect(
    host="localhost", port=5432,
    dbname="monitor_economico", user="monitor_app"
) as conn:
    filas = conn.execute("""
        SELECT periodo, jurisdiccion, volumen_m3,
               variacion_ia, variacion_im_registrada,
               acumulado_m3_publicado, acumulado_ia, fuente
        FROM combustibles_mensual
        ORDER BY jurisdiccion, periodo
    """).fetchall()

for p, j, v, ia, im, acum, aia, fuente in filas:
    if j not in grupos:
        continue

    grupos[j].append({
        "periodo": p.isoformat(),
        "fuente": "politikon_energia_carga_manual",
        "fuente_detalle": fuente,
        "original": numero(v),
        "variacion_interanual": numero(ia, 100),
        "variacion_mensual": numero(im, 100),
        "acumulado_m3": numero(acum),
        "variacion_acumulada": numero(aia, 100)
    })

for jurisdiccion, (clave, nombre) in CONFIG.items():
    registros = grupos[jurisdiccion]
    validar(clave, registros)

    previo = base["indicadores"].get(clave, {})
    anteriores = {r["periodo"] for r in previo.get("registros", [])}
    actuales = {r["periodo"] for r in registros}

    if not anteriores.issubset(actuales):
        raise ValueError(f"Retroceso de datos: {clave}")

    base["indicadores"][clave] = {
        "nombre": nombre,
        "frecuencia": "mensual",
        "unidades": UNIDADES,
        "ultimo_periodo": registros[-1]["periodo"],
        "registros": registros
    }

    print(f"OK | {nombre} | {len(registros)} meses")
    print(registros[-1])

if args.aplicar:
    base["generado_utc"] = datetime.now(timezone.utc).isoformat()
    temporal = SALIDA.with_suffix(".tmp")
    temporal.write_text(
        json.dumps(base, ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8"
    )
    temporal.replace(SALIDA)
    print("OK: JSON actualizado.")
else:
    print("OK: validacion completada. JSON sin modificaciones.")
