import os
import json
import math
from pathlib import Path
from getpass import getpass
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.parse import urlencode

from importar_excel import validar
from actualizar_comercio import actualizar_comercio

ROOT = Path(__file__).resolve().parents[1]
ARCHIVO = ROOT / "data/processed/actividad.json"

API = "https://api.indec.gob.ar/v1"

SERIES = {
    "serie original": "original",
    "serie desestacionalizada": "desestacionalizada",
    "serie tendencia-ciclo": "tendencia_ciclo"
}

CONFIG = {
    "ipi_minero": {
        "codigo_ClaNAE_2010": "eq.B",
        "descripcion": "eq.Nivel General - IPI Minero",
        "order": (
            "periodo.asc,anio.asc,mes.asc,indicador.asc,"
            "cuadro_web.asc,codigo_ClaNAE_2010.asc,"
            "codigo_CPC_2_1.asc,serie.asc,"
            "descripcion.asc,tipo_de_indicador.asc"
        )
    },
    "ipi_manufacturero": {
        "descripcion": "ilike.*nivel general*",
        "order": (
            "periodo.asc,indicador.asc,cuadro_web.asc,"
            "codigo_CLaNAE_2004.asc,descripcion.asc,"
            "serie.asc,tipo_de_indicador.asc"
        )
    }
}


def consultar(endpoint, token):

    parametros = {
        **CONFIG[endpoint],
        "periodo": "gte.202201",
        "tipo_de_indicador": "eq.\u00cdndice",
        "select": "periodo,serie,descripcion,valor",
        "limit": 1000
    }

    datos = []
    offset = 0

    while True:

        parametros["offset"] = offset
        url = f"{API}/{endpoint}?{urlencode(parametros)}"

        solicitud = Request(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json"
            }
        )

        with urlopen(solicitud, timeout=60) as respuesta:
            pagina = json.load(respuesta)

        if not isinstance(pagina, list):
            raise ValueError("Respuesta inesperada")

        datos.extend(pagina)

        if len(pagina) < 1000:
            break

        offset += len(pagina)

        if offset > 20000:
            raise ValueError("Consulta demasiado extensa")

    return datos


def transformar(endpoint, datos):

    meses = {}

    for dato in datos:

        serie = SERIES.get(dato["serie"].strip().lower())

        if not serie:
            continue

        periodo = datetime.strptime(
            str(dato["periodo"]), "%Y%m"
        ).strftime("%Y-%m-01")

        valor = dato["valor"]

        if type(valor) not in (int, float) or not math.isfinite(valor):
            raise ValueError(f"Valor incompleto: {periodo}")

        registro = meses.setdefault(periodo, {
            "periodo": periodo,
            "fuente": "api_indec"
        })

        if serie in registro:
            raise ValueError(f"Serie duplicada: {periodo} {serie}")

        registro[serie] = round(valor, 8)

    filas = [meses[p] for p in sorted(meses)]

    for fila in filas:
        if not all(k in fila for k in SERIES.values()):
            raise ValueError(f"Mes incompleto: {fila['periodo']}")

    validar(endpoint, filas)

    return filas


def main():

    token = os.getenv("INDEC_TOKEN") or getpass("Token INDEC: ")

    if not token.strip():
        raise ValueError("Token no ingresado")

    base = json.loads(ARCHIVO.read_text(encoding="utf-8"))

    actualizados = 0

    for endpoint in CONFIG:

        print(f"\n=== {endpoint.upper()} ===")

        try:

            respuesta = consultar(endpoint, token)
            filas = transformar(endpoint, respuesta)

            anterior = base["indicadores"][endpoint]
            previas = anterior["registros"]

            if (
                filas[0]["periodo"] > previas[0]["periodo"]
                or filas[-1]["periodo"] < anterior["ultimo_periodo"]
                or len(filas) < len(previas)
            ):
                raise ValueError("La API reduce la cobertura historica")

            anterior["registros"] = filas
            anterior["ultimo_periodo"] = filas[-1]["periodo"]

            actualizados += 1

            print(f"OK | {len(filas)} meses | {filas[-1]['periodo']}")

        except Exception as error:

            print(f"RESPALDO CONSERVADO | {error}")

    actualizados += actualizar_comercio(base, token)

    print("\n=== SUPERMERCADOS CATAMARCA ===")

    try:
        from actualizar_catamarca import actualizar_catamarca
        actualizados += actualizar_catamarca(base, token)
    except Exception as error:
        print(f"RESPALDO CONSERVADO | {error}")

    if actualizados:

        base["generado_utc"] = datetime.now(timezone.utc).isoformat()

        temporal = ARCHIVO.with_suffix(".tmp")

        temporal.write_text(
            json.dumps(
                base, ensure_ascii=False,
                indent=2, allow_nan=False
            ),
            encoding="utf-8"
        )

        temporal.replace(ARCHIVO)

    print(f"\nIndicadores actualizados por API: {actualizados}/5")


if __name__ == "__main__":
    main()
