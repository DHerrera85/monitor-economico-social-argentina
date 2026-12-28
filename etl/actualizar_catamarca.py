import os
import json
import math
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
ARCHIVO = ROOT / "data/processed/actividad.json"
API = "https://api.indec.gob.ar/v1/encuesta_supermercados"
CLAVE = "supermercados_catamarca"


def consultar(token, filtros):
    parametros = {
        "periodo": "gte.202101",
        "grupo_de_articulos": "eq.Todos",
        "canal_de_venta": "eq.Todos",
        "medio_de_pago": "eq.Todos",
        "order": "periodo.asc",
        "select": "periodo,valor,unidad_de_medida",
        "limit": 1000,
        **filtros
    }

    solicitud = Request(
        API + "?" + urlencode(parametros),
        headers={
            "Authorization": "Bearer " + token,
            "Accept": "application/json"
        }
    )

    with urlopen(solicitud, timeout=60) as respuesta:
        datos = json.load(respuesta)

    if not isinstance(datos, list) or not datos or len(datos) >= 1000:
        raise ValueError("Respuesta vacia o incompleta")

    resultado = {}

    for fila in datos:
        periodo = str(fila["periodo"])
        valor = fila["valor"]

        if periodo in resultado:
            raise ValueError("Periodo duplicado: " + periodo)

        if type(valor) not in (float, int) or not math.isfinite(valor) or valor <= 0:
            raise ValueError("Valor invalido: " + periodo)

        resultado[periodo] = valor

    return resultado


def variacion(actual, anterior):
    return (actual / anterior - 1) * 100


def actualizar_catamarca(base, token):
    ventas = consultar(token, {
        "jurisdiccion_cod": "eq.10",
        "cuadro_web": "eq.5",
        "serie": "eq.Ventas",
        "tipo_de_precios": "eq.Precios Corrientes",
        "tipo_de_indicador_descripcion": "eq.Ventas totales",
        "unidad_de_medida": "eq.Miles de pesos"
    })

    indices = consultar(token, {
        "jurisdiccion_cod": "eq.00",
        "serie": "eq.Original",
        "tipo_de_precios": "eq.Precios Impl\u00edcitos",
        "tipo_de_indicador": "eq.\u00cdndice",
        "tipo_de_indicador_descripcion": "eq.\u00cdndice de precios impl\u00edcitos"
    })

    if set(ventas) != set(indices):
        raise ValueError("Los periodos de ventas e indices no coinciden")

    periodos = sorted(ventas)

    for i, p in enumerate(periodos):
        anio, mes = int(p[:4]), int(p[4:])

        if (anio - 2021) * 12 + mes - 1 != i:
            raise ValueError("Falta un periodo: " + p)

    nominales = {p: v / 1000 for p, v in ventas.items()}

    reales = {
        p: nominales[p] / (indices[p] / 100)
        for p in periodos
    }

    registros = []

    for p in periodos:
        anio = int(p[:4])
        mes = int(p[4:])

        if anio < 2022:
            continue

        anterior = f"{anio - 1}{mes:02d}"

        acumulado_actual = sum(
            reales[f"{anio}{m:02d}"]
            for m in range(1, mes + 1)
        )

        acumulado_anterior = sum(
            reales[f"{anio - 1}{m:02d}"]
            for m in range(1, mes + 1)
        )

        registros.append({
            "periodo": f"{anio}-{mes:02d}-01",
            "fuente": "api_indec",
            "original": reales[p],
            "ventas_nominales": nominales[p],
            "deflactor_implicito": indices[p],
            "variacion_interanual": variacion(
                reales[p], reales[anterior]
            ),
            "variacion_nominal_interanual": variacion(
                nominales[p], nominales[anterior]
            ),
            "variacion_acumulada": variacion(
                acumulado_actual, acumulado_anterior
            )
        })

    if not registros or registros[-1]["periodo"] < "2026-10-01":
        raise ValueError("Cobertura insuficiente")

    anterior = base["indicadores"].get(CLAVE)

    if anterior:
        if (
            registros[-1]["periodo"] < anterior["ultimo_periodo"]
            or len(registros) < len(anterior["registros"])
        ):
            raise ValueError("Retroceso de cobertura historica")

    base["indicadores"][CLAVE] = {
        "nombre": "Supermercados - Catamarca",
        "frecuencia": "mensual",
        "unidades": {
            "original": "millones de pesos constantes",
            "ventas_nominales": "millones de pesos corrientes",
            "deflactor_implicito": "indice",
            "variacion_interanual": "porcentaje",
            "variacion_nominal_interanual": "porcentaje",
            "variacion_acumulada": "porcentaje"
        },
        "ultimo_periodo": registros[-1]["periodo"],
        "registros": registros
    }

    print(f"OK | {len(registros)} meses")
    print("\n=== ULTIMOS REGISTROS ===")

    for r in registros[-3:]:
        print(
            r["periodo"],
            f"Nominal: {r['ventas_nominales']:.2f}",
            f"Interanual real: {r['variacion_interanual']:.2f}%",
            f"Acumulado: {r['variacion_acumulada']:.2f}%"
        )

    return 1


def main():
    token = os.environ["INDEC_TOKEN"]
    base = json.loads(ARCHIVO.read_text(encoding="utf-8"))

    actualizar_catamarca(base, token)

    base["generado_utc"] = datetime.now(timezone.utc).isoformat()

    temporal = ARCHIVO.with_suffix(".tmp")

    temporal.write_text(
        json.dumps(
            base,
            ensure_ascii=False,
            indent=2,
            allow_nan=False
        ),
        encoding="utf-8"
    )

    temporal.replace(ARCHIVO)
    print("\nJSON ACTUALIZADO CORRECTAMENTE")


if __name__ == "__main__":
    main()
