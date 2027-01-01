import argparse
import csv
from decimal import Decimal
from datetime import date
import psycopg

parser = argparse.ArgumentParser()
parser.add_argument("archivo")
parser.add_argument("--aplicar", action="store_true")
args = parser.parse_args()

registros = {}

with open(args.archivo, encoding="utf-8-sig", errors="replace") as f:
    for fila in csv.DictReader(f, delimiter=";"):
        if fila["Codigo"].strip() != "0":
            continue
        if fila["Region"].strip().casefold() not in ("nacional", "total nacional"):
            continue

        p = fila["Periodo"].strip()
        periodo = date(int(p[:4]), int(p[4:6]), 1)

        if periodo.year < 2023:
            continue

        indice = Decimal(fila["Indice_IPC"].replace(",", "."))

        if not indice.is_finite() or indice <= 0:
            raise ValueError(f"IPC invalido: {periodo}")

        if periodo in registros:
            raise ValueError(f"Periodo duplicado: {periodo}")

        registros[periodo] = indice

if not registros:
    raise ValueError("No se encontro IPC nacional")

print(f"Registros IPC: {len(registros)}")
print(f"Desde: {min(registros)}")
print(f"Hasta: {max(registros)}")

if args.aplicar:
    with psycopg.connect(
        host="localhost", port=5432,
        dbname="monitor_economico", user="monitor_app"
    ) as conn:
        with conn.cursor() as cur:
            cur.executemany("""
                INSERT INTO public.transferencias_automaticas_mensual
                    (periodo, ipc_indice)
                VALUES (%s, %s)
                ON CONFLICT (periodo) DO UPDATE SET
                    ipc_indice = EXCLUDED.ipc_indice,
                    actualizado_en = NOW()
            """, sorted(registros.items()))
    print("OK: IPC oficial actualizado.")
else:
    print("OK: validacion sin modificar PostgreSQL.")
