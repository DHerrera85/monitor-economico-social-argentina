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
ws = wb["Carga Monitor DNAP"]

campos = ("periodo", "nacion_millones",
          "catamarca_millones", "ipc_indice")

if tuple(c.value for c in ws[1][:4]) != campos:
    raise ValueError("Encabezados incorrectos")

registros = []
periodos = set()

for periodo, *valores in ws.iter_rows(
    min_row=2, max_col=4, values_only=True
):
    if all(v in (None, "") for v in valores):
        continue

    if isinstance(periodo, datetime):
        periodo = periodo.date()
    elif isinstance(periodo, str):
        periodo = date.fromisoformat(periodo)

    if not isinstance(periodo, date) or periodo.day != 1:
        raise ValueError(f"Periodo invalido: {periodo}")

    if periodo in periodos:
        raise ValueError(f"Periodo duplicado: {periodo}")

    periodos.add(periodo)

    n, c, ipc = [
        None if v in (None, "") else Decimal(str(v))
        for v in valores
    ]

    if any(v is not None and not v.is_finite()
           for v in (n, c, ipc)):
        raise ValueError(f"Valor invalido: {periodo}")

    if n is not None and n < 0:
        raise ValueError(f"Nacion negativa: {periodo}")
    if c is not None and c < 0:
        raise ValueError(f"Catamarca negativa: {periodo}")
    if n is not None and c is not None and c > n:
        raise ValueError(f"Montos inconsistentes: {periodo}")
    if ipc is not None and ipc <= 0:
        raise ValueError(f"IPC invalido: {periodo}")

    registros.append((periodo, n, c, ipc))

wb.close()

if not registros:
    raise ValueError("No hay datos para importar")

print(f"Registros validos: {len(registros)}")
print(f"Periodos completos: {sum(all(v is not None for v in r) for r in registros)}")
print(f"Desde: {min(periodos)}")
print(f"Hasta: {max(periodos)}")

if not args.aplicar:
    print("OK: validacion sin modificar PostgreSQL.")
    raise SystemExit(0)

sql = """
INSERT INTO public.transferencias_automaticas_mensual AS t
    (periodo, nacion_millones, catamarca_millones, ipc_indice)
VALUES (%s, %s, %s, %s)
ON CONFLICT (periodo) DO UPDATE SET
    nacion_millones = COALESCE(EXCLUDED.nacion_millones, t.nacion_millones),
    catamarca_millones = COALESCE(EXCLUDED.catamarca_millones, t.catamarca_millones),
    ipc_indice = COALESCE(EXCLUDED.ipc_indice, t.ipc_indice),
    actualizado_en = NOW();
"""

with psycopg.connect(
    host="localhost", port=5432,
    dbname="monitor_economico", user="monitor_app"
) as conn:
    with conn.cursor() as cur:
        cur.executemany(sql, registros)

print(f"OK: {len(registros)} registros procesados.")
