import json
import math
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from importar_excel import validar

API = "https://api.indec.gob.ar/v1"

CONFIG = {
    "supermercados": (
        "encuesta_supermercados",
        "Supermercados",
        {"jurisdiccion_nom": "eq.Total del pa\u00eds"}
    ),
    "autoservicios": (
        "encuesta_autoservicios",
        "Autoservicios mayoristas (Tipo B)",
        {
            "area_geografica_nom": "eq.Total del pa\u00eds",
            "tipo_de_comprobante": "eq.Tipo B"
        }
    )
}

CAMPOS = {
    ("Original", "\u00cdndice"): "original",
    ("Desestacionalizada", "\u00cdndice"): "desestacionalizada",
    ("Tendencia-ciclo", "\u00cdndice"): "tendencia_ciclo",
    ("Original", "Variaci\u00f3n porcentual interanual"): "variacion_interanual",
    ("Desestacionalizada", "Variaci\u00f3n porcentual intermensual"): "variacion_mensual",
    ("Tendencia-ciclo", "Variaci\u00f3n porcentual intermensual"): "variacion_tendencia",
    ("Original", "Variaci\u00f3n porcentual acumulada interanual"): "variacion_acumulada"
}


def consultar(endpoint, filtros, token):

    parametros = {
        "cuadro_web": "eq.1",
        "periodo": "gte.202201",
        "tipo_de_precios": "eq.Precios Constantes",
        "grupo_de_articulos": "eq.Todos",
        "canal_de_venta": "eq.Todos",
        "medio_de_pago": "eq.Todos",
        "select": "periodo,serie,tipo_de_indicador,tipo_de_indicador_descripcion,unidad_de_medida,valor",
        "order": "periodo.asc,serie.asc,tipo_de_indicador.asc,tipo_de_indicador_descripcion.asc,unidad_de_medida.asc",
        "limit": 1000,
        **filtros
    }

    resultado = []
    offset = 0

    while True:

        parametros["offset"] = offset

        solicitud = Request(
            f"{API}/{endpoint}?{urlencode(parametros)}",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json"
            }
        )

        with urlopen(solicitud, timeout=60) as respuesta:
            pagina = json.load(respuesta)

        if not isinstance(pagina, list):
            raise ValueError("Respuesta inesperada")

        resultado.extend(pagina)

        if len(pagina) < 1000:
            break

        offset += len(pagina)

        if offset > 20000:
            raise ValueError("Limite de paginacion alcanzado")

    return resultado


def transformar(clave, datos):

    meses = {}

    for dato in datos:

        campo = CAMPOS.get((
            dato["serie"],
            dato["tipo_de_indicador"]
        ))

        if campo is None:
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

        if campo in registro:
            raise ValueError(f"Registro duplicado: {periodo} {campo}")

        registro[campo] = round(valor, 8)

    filas = [meses[p] for p in sorted(meses)]

    validar(clave, filas)

    if filas[0]["periodo"] != "2022-01-01":
        raise ValueError("Cobertura historica incompleta")

    for fila in filas:

        if not all(c in fila for c in CAMPOS.values()):
            raise ValueError(f"Mes incompleto: {fila['periodo']}")

    return filas


def actualizar_comercio(base, token):

    correctos = 0

    for clave, (endpoint, nombre, filtros) in CONFIG.items():

        print(f"\n=== {nombre.upper()} ===")

        try:

            datos = consultar(endpoint, filtros, token)
            filas = transformar(clave, datos)

            anterior = base["indicadores"].get(clave)

            if anterior and (
                filas[-1]["periodo"] < anterior["ultimo_periodo"]
                or len(filas) < len(anterior["registros"])
            ):
                raise ValueError("Retroceso de datos")

            base["indicadores"][clave] = {
                "nombre": nombre,
                "frecuencia": "mensual",
                "unidades": {
                    c: "porcentaje" if c.startswith("variacion_") else "indice"
                    for c in CAMPOS.values()
                },
                "ultimo_periodo": filas[-1]["periodo"],
                "registros": filas
            }

            correctos += 1

            print(f"OK | {len(filas)} meses | {filas[-1]['periodo']}")

            ultimo = filas[-1]

            for campo in [
                "variacion_interanual",
                "variacion_mensual",
                "variacion_acumulada"
            ]:
                print(f"{campo}: {ultimo[campo]:.2f}%")

        except Exception as error:
            print(f"NO ACTUALIZADO | {error}")

    return correctos
