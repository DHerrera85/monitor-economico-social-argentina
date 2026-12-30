# Monitor Económico y Social - Argentina

Proyecto independiente de Daniel Arturo Herrera.

## Objetivo

Visualización pública de indicadores económicos y sociales,
orientada al análisis de políticas públicas.

## Indicadores disponibles

- EMAE
- EMAE Sectorial
- IPI Manufacturero
- IPI Minero
- Capacidad Instalada (UCII)
- ISAC Construcción

## Tecnologías

HTML, CSS, JavaScript, Chart.js, Python, JSON y REST API
con filtros PostgREST.

## Actualización mensual

1. Consultar las publicaciones oficiales del INDEC.
2. Actualizar el respaldo consolidado cuando sea necesario.
3. Guardarlo como data/raw/actividad.xlsx.
4. Ejecutar python etl/importar_excel.py.
5. Ejecutar python etl/actualizar_api.py.
6. Ingresar el token de INDEC de forma privada.
7. Ejecutar las pruebas de integridad.
8. Revisar el dashboard y publicar los datos validados.

## Desarrollo local

python -m pip install -r requirements.txt

python -m http.server 8620 --bind 127.0.0.1

http://127.0.0.1:8620/

## Pruebas

python -m unittest discover -s tests

## Seguridad

El token de INDEC nunca debe incorporarse al repositorio
ni al JavaScript público.

Los archivos originales permanecen en data/raw/,
excluidos mediante .gitignore.

## Fuentes

- INDEC: https://www.indec.gob.ar/
- API INDEC: https://api.indec.gob.ar/docs

Los datos procedentes del Catálogo API-INDEC se reutilizan
con atribución conforme a las condiciones de su fuente.

## Próximas etapas

- Automatización con GitHub Actions.
- Conexiones adicionales a fuentes oficiales.
- PostgreSQL y API propia mediante PostgREST.
- Mercado laboral, inflación y comercio exterior.


## Exportacion de graficos

1. Abrir el dashboard.
2. Seleccionar indicador, serie y periodo.
3. Presionar Copiar grafico.
4. Pegar la imagen en Word con Ctrl+V.

Si el navegador no permite copiar imagenes, utilizar
Descargar PNG e insertar la imagen desde Word.

El cuadro anual se genera automaticamente a partir
de los datos normalizados.


## Consumo y comercio

- Encuesta de Supermercados.
- Encuesta de Autoservicios Mayoristas (comprobantes tipo B).

Ambas series utilizan el Cuadro 1 de INDEC,
total nacional y precios constantes.

La actualizacion se realiza mediante el comando:

python etl/actualizar_api.py

Fuentes:

- https://api.indec.gob.ar/datasets/encuesta_supermercados
- https://api.indec.gob.ar/datasets/encuesta_autoservicios


### Supermercados - Catamarca

Fuente: Encuesta de Supermercados del INDEC (API PostgREST).

- Ventas nominales provinciales.
- Deflactor nacional: indice de precios implicitos de supermercados.
- Ventas reales = ventas nominales / (deflactor / 100).
- Variaciones nominales, reales interanuales y acumuladas.
- Metodologia cotejada con la base historica de Politikon Chaco.
- Actualizacion integrada mediante `python etl/actualizar_api.py`.
- El IPC Nacional constituye un indicador independiente.

## Combustibles y PostgreSQL

- Ventas de naftas y gasoil de Nacion y Catamarca.
- Carga manual desde Excel y almacenamiento en PostgreSQL.
- Exportacion a JSON para GitHub Pages.
- Esquema: sql/001_combustibles_mensual.sql.

Actualizacion mensual, con PGPASSWORD configurada temporalmente:

    python etl/importar_combustibles.py "ruta.xlsx" --aplicar
    python etl/exportar_combustibles.py --aplicar

No publicar contrasenas ni archivos de carga privados.

## Monitor en linea

https://dherrera85.github.io/monitor-economico-social-argentina/
