import argparse
from datetime import date, datetime
from decimal import Decimal
from openpyxl import load_workbook
import psycopg

parser = argparse.ArgumentParser()
parser.add_argument("archivo")
parser.add_argument("--aplicar", action="store_true")
args = parser.parse_args()

wb = load_workbook(args.archivo, read_only=True, data_only=True)
ws = wb["Carga"]

esperados = (
    "periodo", "jurisdiccion", "volumen_m3",
    "variacion_ia", "variacion_im_registrada",
    "acumulado_m3_publicado", "acumulado_ia"
)

encabezados = tuple(c.value for c in ws[7][1:8])
if encabezados != esperados:
    raise ValueError(f"Encabezados inesperados: {encabezados}")

registros = []
claves = set()

for fila in ws.iter_rows(
    min_row=8, min_col=2, max_col=8, values_only=True
):
    periodo, jurisdiccion, *valores = fila

    if all(v is None for v in valores):
        continue

    if periodo is None or not jurisdiccion or any(v is None for v in valores):
        raise ValueError(f"Fila incompleta: {fila}")

    if isinstance(periodo, datetime):
        periodo = periodo.date()
    elif isinstance(periodo, str):
        periodo = date.fromisoformat(
            periodo + "-01" if len(periodo) == 7 else periodo
        )

    if not isinstance(periodo, date) or periodo.day != 1:
        raise ValueError(f"Periodo invalido: {periodo}")

    jurisdiccion = jurisdiccion.strip()
    clave = (periodo, jurisdiccion)

    if clave in claves:
        raise ValueError(f"Registro duplicado: {clave}")

    claves.add(clave)
    numeros = [Decimal(str(v)) for v in valores]

    if not all(v.is_finite() for v in numeros):
        raise ValueError(f"Valor numerico invalido: {clave}")

    if numeros[0] < 0 or numeros[3] < 0:
        raise ValueError(f"Volumen negativo: {clave}")

    registros.append((
        periodo, jurisdiccion, *numeros,
        "Politikon Chaco / carga manual"
    ))

wb.close()

if not registros:
    raise ValueError("No se encontraron registros")

print(f"Registros validos: {len(registros)}")
print(f"Primer periodo: {min(r[0] for r in registros)}")
print(f"Ultimo periodo: {max(r[0] for r in registros)}")
print(f"Jurisdicciones: {sorted({r[1] for r in registros})}")

if not args.aplicar:
    print("OK: validacion completada. No se modifico PostgreSQL.")
    raise SystemExit(0)

sql = """
INSERT INTO public.combustibles_mensual (
    periodo, jurisdiccion, volumen_m3, variacion_ia,
    variacion_im_registrada, acumulado_m3_publicado,
    acumulado_ia, fuente
)
VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
ON CONFLICT (periodo, jurisdiccion) DO UPDATE SET
    volumen_m3 = EXCLUDED.volumen_m3,
    variacion_ia = EXCLUDED.variacion_ia,
    variacion_im_registrada = EXCLUDED.variacion_im_registrada,
    acumulado_m3_publicado = EXCLUDED.acumulado_m3_publicado,
    acumulado_ia = EXCLUDED.acumulado_ia,
    fuente = EXCLUDED.fuente,
    actualizado_en = NOW();
"""

with psycopg.connect(
    host="localhost", port=5432,
    dbname="monitor_economico", user="monitor_app"
) as conn:
    with conn.cursor() as cur:
        cur.executemany(sql, registros)

print(f"OK: {len(registros)} registros procesados en PostgreSQL.")
