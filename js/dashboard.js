"use strict";

const $ = id => document.getElementById(id);

const config = {
    emae: ["EMAE", "desestacionalizada"],
    emae_sectorial: ["EMAE Sectorial", "agricultura"],
    ipi_manufacturero: ["IPI Manufacturero", "desestacionalizada"],
    ipi_minero: ["IPI Minero", "desestacionalizada"],
    ucii: ["Capacidad Instalada", "nivel_general"],
    isac: ["ISAC Construcción", "desestacionalizada"],
    supermercados: ["Supermercados", "desestacionalizada"],
    autoservicios: ["Autoservicios mayoristas (Tipo B)", "desestacionalizada"],
    supermercados_catamarca: ["Supermercados - Catamarca", "variacion_interanual"],
    combustibles_nacion: ["Combustibles - Nación", "variacion_interanual"],
    combustibles_catamarca: ["Combustibles - Catamarca", "variacion_interanual"],
    transferencias_nacion: ["Transferencias - Nación", "variacion_interanual"],
    transferencias_catamarca: ["Transferencias - Catamarca", "variacion_interanual"]
};

const esCombustibles = id => id.startsWith("combustibles_");

const esTransferencias = id => id.startsWith("transferencias_");

const nombres = {
    transferencias_nominales: "Transferencias nominales ($ millones)",
    acumulado_nominal: "Acumulado nominal ($ millones)",
    acumulado_real: "Acumulado real (precios de dic. 2016)",
    acumulado_m3: "Volumen acumulado registrado (m³)",
    original: "Serie original",
    desestacionalizada: "Serie desestacionalizada",
    tendencia_ciclo: "Tendencia-ciclo",
    variacion_interanual: "Variación interanual",
    variacion_mensual: "Variación mensual",
    variacion_acumulada: "Variación acumulada anual",
    variacion_nominal_interanual: "Variación nominal interanual",
    ventas_nominales: "Ventas nominales (millones de pesos)",
    deflactor_implicito: "Índice de precios implícitos",
    variacion_tendencia: "Variación tendencia-ciclo",
    nivel_general: "Nivel general",
    agricultura: "Agricultura y ganadería",
    mineria: "Explotación de minas y canteras",
    industria: "Industria manufacturera",
    electricidad: "Electricidad, gas y agua",
    comercio: "Comercio mayorista y minorista",
    hoteles: "Hoteles y restaurantes",
    transporte: "Transporte y comunicaciones",
    finanzas: "Intermediación financiera",
    inmobiliarias: "Actividades inmobiliarias y empresariales",
    administracion_publica: "Administración pública",
    ensenanza: "Enseñanza",
    salud: "Servicios sociales y de salud",
    edicion: "Edición e impresión",
    petroleo: "Refinación del petróleo",
    minerales_no_metalicos: "Minerales no metálicos",
    metalicas_basicas: "Industrias metálicas básicas"
};

let base, chart, serieVisible = [];

const label = k =>
    (esTransferencias($("indicador")?.value || "") && k === "original")
    ? "Transferencias reales ($ millones de dic. 2016)" :
    (esCombustibles($("indicador")?.value || "") && k === "original")
    ? "Ventas de combustibles (m³)" :
    ($("indicador")?.value === "supermercados_catamarca" && k === "original")
    ? "Ventas reales (millones de pesos constantes)"
    : nombres[k] ||
    k.replaceAll("_", " ").replace(/^./, c => c.toUpperCase());

const numero = v => Number.isFinite(v)
    ? v.toLocaleString("es-AR", {maximumFractionDigits: 2})
    : "—";

const formato = (v, unidad) => Number.isFinite(v)
    ? numero(v) + (unidad === "porcentaje" ? "%" : unidad === "pp" ? " p.p." : unidad === "m3" ? " m³" : "")
    : "—";

const fecha = v => new Intl.DateTimeFormat("es-AR", {
    month: "short", year: "numeric", timeZone: "UTC"
}).format(new Date(v + "T00:00:00Z"));

function comparar(a, b, puntos = false) {
    if (!Number.isFinite(a) || !Number.isFinite(b)) return null;
    if (puntos) return a - b;
    return b !== 0 ? (a / b - 1) * 100 : null;
}


function acumuladaAnual(registros, campo) {
    const ultimo = registros.at(-1);
    const anio = Number(ultimo.periodo.slice(0, 4));
    const mes = Number(ultimo.periodo.slice(5, 7));

    const actual = registros.filter(r =>
        Number(r.periodo.slice(0, 4)) === anio &&
        Number(r.periodo.slice(5, 7)) <= mes
    );

    const anterior = registros.filter(r =>
        Number(r.periodo.slice(0, 4)) === anio - 1 &&
        Number(r.periodo.slice(5, 7)) <= mes
    );

    if (actual.length !== mes || anterior.length !== mes) return null;

    const suma = filas => filas.reduce((s, r) => s + r[campo], 0);

    return comparar(suma(actual), suma(anterior));
}

function textoFuente(f) {
    return {
        api_indec: "API directa INDEC",
        monitor_consolidado: "Monitor consolidado",
        carga_manual: "Carga manual de respaldo",
        politikon_energia_carga_manual: "Politikon Chaco / Secretaría de Energía",
        transferencias_historicas: "DNAP / Politikon Chaco - IPC INDEC",
        transferencias_dnap: "DNAP - IPC INDEC"
    }[f] || "INDEC";
}

function tarjetas() {
    $("tarjetas").replaceChildren();

    for (const [id, [nombre]] of Object.entries(config)) {
        const d = base.indicadores[id];
        const r = esTransferencias(id)
            ? [...d.registros].reverse().find(r => Number.isFinite(r.variacion_interanual))
              || d.registros.at(-1)
            : d.registros.at(-1);
        const anterior = d.registros.at(-13);

        let valor, leyenda;

        if (esTransferencias(id) || id === "supermercados_catamarca") {
            valor = formato(r.variacion_interanual, "porcentaje");
            leyenda = "Variación real interanual";
        } else if (id === "ucii") {
            valor = formato(r.nivel_general, "porcentaje");
            leyenda = "Nivel general";
        } else if (id === "emae_sectorial") {
            valor = Object.keys(d.unidades).filter(
                k => comparar(r[k], anterior?.[k]) > 0
            ).length + "/15";
            leyenda = "Sectores en crecimiento interanual";
        } else {
            const variacion = Number.isFinite(r.variacion_interanual)
                ? r.variacion_interanual
                : comparar(r.original, anterior?.original);

            valor = formato(variacion, "porcentaje");
            leyenda = "Variación interanual";
        }

        const boton = document.createElement("button");
        boton.className = "card";
        boton.dataset.id = id;
        boton.innerHTML = `
            <div class="card-name">${nombre}</div>
            <div class="card-value ${valor.startsWith("-") ? "negative" : ""}">${valor}</div>
            <div class="caption">${leyenda}</div>
            <div class="caption">${fecha(r.periodo)} · ${textoFuente(r.fuente)}</div>
        `;
        boton.onclick = () => {
            $("indicador").value = id;
            cargarSeries();
            $("explorador").scrollIntoView({behavior: "smooth"});
        };

        $("tarjetas").append(boton);
    }
}

function cargarSeries() {
    const id = $("indicador").value;
    const d = base.indicadores[id];

    $("serie").replaceChildren();

    for (const k of Object.keys(d.unidades)) {
        $("serie").add(new Option(label(k), k));
    }

    $("serie").value = config[id][1];
    render();
}

function estadistica(titulo, valor, detalle = "") {
    return `<div class="stat">
        <div class="caption">${titulo}</div>
        <strong class="${valor.startsWith("-") ? "negative" : ""}">${valor}</strong>
        <div class="caption">${detalle}</div>
    </div>`;
}

const puntosDestacados = {
    id: "puntosDestacados",

    afterDatasetsDraw(chart) {
        const valores = chart.data.datasets[0].data;
        const puntos = chart.getDatasetMeta(0).data;
        if (!valores.length) return;

        const indices = new Set([
            0,
            valores.length - 1,
            valores.indexOf(Math.min(...valores.filter(Number.isFinite))),
            valores.indexOf(Math.max(...valores.filter(Number.isFinite)))
        ]);

        const ctx = chart.ctx;
        const usados = [];

        ctx.save();
        ctx.font = "600 11px Arial";

        for (const i of indices) {
            if (!Number.isFinite(valores[i]) || !puntos[i]) continue;
            const p = puntos[i];
            const texto = numero(valores[i]);
            const ancho = ctx.measureText(texto).width;

            ctx.fillStyle = "#087c85";
            ctx.beginPath();
            ctx.arc(p.x, p.y, 4, 0, Math.PI * 2);
            ctx.fill();

            const x = Math.max(4, Math.min(
                p.x - ancho / 2, chart.width - ancho - 4
            ));

            let y = Math.max(13, p.y - 10);

            if (usados.some(o => Math.abs(o.y-y) < 13 &&
                Math.abs(o.x-x) < ancho + 10)) {
                y = Math.min(chart.height - 5, p.y + 20);
            }

            ctx.fillStyle = "#142e49";
            ctx.fillText(texto, x, y);
            usados.push({x, y});
        }

        ctx.restore();
    }
};

function render() {
    const id = $("indicador").value;
    const campo = $("serie").value;
    const d = base.indicadores[id];
    const unidad = d.unidades[campo];
    const periodo = $("periodo").value;

    serieVisible = d.registros.filter(
        r => periodo === "all" || periodo === "12" || r.periodo >= periodo
    );

    if (!serieVisible.length) serieVisible = d.registros;

    if (periodo === "12") serieVisible = serieVisible.slice(-12);

    const primero = serieVisible[0];
    const ultimo = serieVisible.at(-1);
    const validos = serieVisible.filter(r => Number.isFinite(r[campo]));
    const max = validos.reduce((a,b) => a[campo] >= b[campo] ? a : b, validos[0] || ultimo);
    const min = validos.reduce((a,b) => a[campo] <= b[campo] ? a : b, validos[0] || ultimo);

    $("titulo-indicador").textContent = config[id][0];
    $("fuente").textContent =
        `${esTransferencias(id) ? "Recursos federales" : esCombustibles(id) ? "Ventas de combustibles" : "Datos INDEC"} · ${textoFuente(ultimo.fuente)} · ${fecha(ultimo.periodo)}`;

    if (id === "supermercados_catamarca") {
        $("fuente").textContent +=
            " | Cálculo propio con deflactor implícito INDEC";
    }

    document.querySelectorAll(".card").forEach(
        c => c.classList.toggle("active", c.dataset.id === id)
    );

    $("estadisticas").innerHTML = [
        estadistica("Inicio", formato(primero[campo], unidad), fecha(primero.periodo)),
        estadistica("Último", formato(ultimo[campo], unidad), fecha(ultimo.periodo)),
        estadistica("Máximo", formato(max[campo], unidad), fecha(max.periodo)),
        estadistica("Mínimo", formato(min[campo], unidad), fecha(min.periodo))
    ].join("");

    const prev = d.registros.at(-2);
    const anual = d.registros.at(-13);
    let metricas = [];

    if (esTransferencias(id)) {
        const r = [...d.registros].reverse().find(x => Number.isFinite(x.variacion_interanual));
        metricas.push(
            estadistica("Variación real interanual",
                formato(r?.variacion_interanual, "porcentaje"), r ? fecha(r.periodo) : ""),
            estadistica("Variación real mensual",
                formato(r?.variacion_mensual, "porcentaje"), r ? fecha(r.periodo) : ""),
            estadistica("Variación real acumulada",
                formato(r?.variacion_acumulada, "porcentaje"), r ? fecha(r.periodo) : ""),
            estadistica("Variación nominal interanual",
                formato(ultimo.variacion_nominal_interanual, "porcentaje"), fecha(ultimo.periodo))
        );
    } else if (id === "supermercados_catamarca") {
        metricas.push(
            estadistica("Variación real interanual",
                formato(ultimo.variacion_interanual, "porcentaje")),
            estadistica("Variación nominal interanual",
                formato(ultimo.variacion_nominal_interanual, "porcentaje"))
        );
    } else if (id === "ucii") {
        metricas.push(
            estadistica("Cambio mensual", formato(comparar(ultimo[campo], prev?.[campo], true), "pp")),
            estadistica("Cambio interanual", formato(comparar(ultimo[campo], anual?.[campo], true), "pp"))
        );
    } else if (id === "emae_sectorial") {
        metricas.push(
            estadistica("Variación interanual", formato(comparar(ultimo[campo], anual?.[campo]), "porcentaje"))
        );
    } else {
        metricas.push(
            estadistica(esCombustibles(id) ? "Variación mensual" : "Variación mensual desest.", formato(
                Number.isFinite(ultimo.variacion_mensual) ? ultimo.variacion_mensual :
                comparar(ultimo.desestacionalizada, prev?.desestacionalizada), "porcentaje")),
            estadistica("Variación interanual", formato(
                Number.isFinite(ultimo.variacion_interanual) ? ultimo.variacion_interanual :
                comparar(ultimo.original, anual?.original), "porcentaje"))
        );
    }


    if (id !== "ucii" && !esTransferencias(id)) {
        const campoAcumulado = id === "emae_sectorial" ? campo : "original";

        metricas.push(estadistica(
            "Acumulado anual",
            formato(ultimo.variacion_acumulada ?? acumuladaAnual(d.registros, campoAcumulado), "porcentaje")
        ));
    }

    if (!campo.startsWith("variacion_")) {
        metricas.push(estadistica(
            "Cambio en período seleccionado",
            formato(comparar(ultimo[campo], primero[campo], id === "ucii"),
                id === "ucii" ? "pp" : "porcentaje")
        ));
    }

    $("variaciones").innerHTML = metricas.join("");

    if (chart) chart.destroy();

    if (typeof Chart !== "undefined") {
        chart = new Chart($("grafico"), {
            type: "line",
            data: {
                labels: serieVisible.map(r => fecha(r.periodo)),
                datasets: [{
                    label: label(campo),
                    data: serieVisible.map(r => r[campo]),
                    borderColor: "#23628c",
                    backgroundColor: "#23628c18",
                    fill: true,
                    borderWidth: 2,
                    pointRadius: 0,
                    pointHoverRadius: 5
                }]
            },
            plugins: [puntosDestacados],
            options: {
                responsive: true,
                maintainAspectRatio: false,
                animation: false,
                layout: {padding: {top: 26, right: 14}},
                interaction: {intersect: false, mode: "index"},
                plugins: {
                    legend: {display: false},
                    tooltip: {callbacks: {
                        label: c => formato(c.parsed.y, unidad)
                    }}
                },
                scales: {x: {ticks: {maxTicksLimit: 9}}}
            }
        });
    }

    renderTablas(id, d, campo, unidad);
}

function renderTablas(id, d, campo, unidad) {
    const ultimo = d.registros.at(-1);
    const anual = d.registros.at(-13);
    $("sectores").innerHTML = "";

    if (esTransferencias(id)) {
        const ultimoReal = [...d.registros].reverse().find(r => Number.isFinite(r.original));
        const corte = ultimoReal?.periodo.slice(5,7);
        const anios = [...new Set(d.registros.map(r => r.periodo.slice(0,4)))];
        const filas = anios.map(a => {
            const r = d.registros.find(x => x.periodo === `${a}-${corte}-01`);
            const cierre = d.registros.find(x => x.periodo === `${a}-12-01`);
            return `<tr><th>${a}</th>
                <td>${numero(cierre?.acumulado_nominal)}</td>
                <td>${numero(r?.acumulado_real)}</td>
                <td>${formato(r?.variacion_acumulada, "porcentaje")}</td></tr>`;
        }).join("");
        $("sectores").innerHTML = `
            <h2>Comparativo historico</h2>
            <p class="caption">Montos en millones de pesos. Comparacion real hasta el mismo mes (${corte}). Base dic. 2016.</p>
            <div class="table-wrap"><table><thead><tr>
            <th>Anio</th><th>Cierre nominal</th><th>Acumulado real comparable</th>
            <th>Variacion real acumulada</th></tr></thead><tbody>${filas}</tbody></table></div>`;
    }

    if (id === "emae_sectorial" || id === "ucii") {
        const puntos = id === "ucii";

        const filas = Object.keys(d.unidades)
            .filter(k => k !== "nivel_general")
            .map(k => ({
                nombre: label(k),
                nivel: ultimo[k],
                cambio: comparar(ultimo[k], anual?.[k], puntos)
            }))
            .sort((a,b) => (b.cambio ?? -Infinity) - (a.cambio ?? -Infinity));

        $("sectores").innerHTML = `
            <h2>Comparación sectorial</h2>
            <div class="table-wrap"><table>
            <thead><tr><th>Sector</th><th>Nivel</th><th>Variación interanual</th></tr></thead>
            <tbody>${filas.map(r => `
                <tr><td>${r.nombre}</td>
                <td>${formato(r.nivel, unidad)}</td>
                <td class="${r.cambio >= 0 ? "positive" : "negative"}">
                ${formato(r.cambio, puntos ? "pp" : "porcentaje")}</td></tr>
            `).join("")}</tbody></table></div>`;
    }

    $("historial").innerHTML = `
        <h2 style="margin-top:24px">Últimos doce meses</h2>
        <div class="table-wrap"><table>
        <thead><tr><th>Período</th><th>${label(campo)}</th></tr></thead>
        <tbody>${d.registros.slice(-12).reverse().map(r => `
            <tr><td>${fecha(r.periodo)}</td>
            <td class="${r[campo] < 0 ? "negative" : ""}">${formato(r[campo], unidad)}</td></tr>
        `).join("")}</tbody></table></div>`;
}

$("descargar").onclick = () => {
    const campo = $("serie").value;

    const csv = "\uFEFFperiodo;" + campo + "\r\n" +
        serieVisible.map(r =>
            `${r.periodo};${String(r[campo] ?? "").replace(".", ",")}`
        ).join("\r\n");

    const url = URL.createObjectURL(new Blob([csv], {
        type: "text/csv;charset=utf-8"
    }));

    const a = document.createElement("a");
    a.href = url;
    a.download = `${$("indicador").value}_${campo}.csv`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
};

$("indicador").onchange = cargarSeries;
$("serie").onchange = render;
$("periodo").onchange = render;

async function iniciar() {
    const respuesta = await fetch("./data/processed/actividad.json");

    if (!respuesta.ok) throw new Error("No se pudieron cargar los datos");

    base = await respuesta.json();

    $("actualizacion").textContent = "Datos procesados: " +
        new Date(base.generado_utc).toLocaleDateString("es-AR");

    for (const [id, [nombre]] of Object.entries(config)) {
        $("indicador").add(new Option(nombre, id));
    }

    tarjetas();
    iniciarResumenAnual();
    cargarSeries();

    if (typeof Chart === "undefined") {
        $("estado").textContent =
            "No se pudo cargar Chart.js. Las tablas siguen disponibles.";
    }
}

iniciar().catch(error => $("estado").textContent = error.message);


const mesesAnuales = [
    "Enero", "Febrero", "Marzo", "Abril",
    "Mayo", "Junio", "Julio", "Agosto",
    "Septiembre", "Octubre", "Noviembre", "Diciembre"
];

function iniciarResumenAnual() {

    const anios = new Set();

    for (const d of Object.values(base.indicadores)) {
        d.registros.forEach(r => anios.add(r.periodo.slice(0,4)));
    }

    const selector = $("anio-resumen");

    selector.replaceChildren();

    [...anios].sort().reverse().forEach(
        a => selector.add(new Option(a, a))
    );

    selector.onchange = renderResumenAnual;

    renderResumenAnual();
}

function renderResumenAnual() {

    const anio = Number($("anio-resumen").value);

    const filas = [
        ["Actividad general", "EMAE", "emae"],
        ["Industria", "IPI Manufacturero", "ipi_manufacturero"],
        ["Industria", "Capacidad instalada", "ucii"],
        ["Construccion", "ISAC", "isac"],
        ["Mineria", "IPI Minero", "ipi_minero"],
        ["Consumo", "Supermercados", "supermercados"],
        ["Consumo", "Autoservicios mayoristas (Tipo B)", "autoservicios"],
        ["Consumo", "Supermercados - Catamarca", "supermercados_catamarca"],
        ["Consumo", "Combustibles - Nación", "combustibles_nacion"],
        ["Consumo", "Combustibles - Catamarca", "combustibles_catamarca"],
        ["Recursos federales", "Transferencias - Nación", "transferencias_nacion"],
        ["Recursos federales", "Transferencias - Catamarca", "transferencias_catamarca"]
    ];

    const cuerpo = filas.map(([categoria, nombre, id]) => {

        const registros = base.indicadores[id].registros;

        const porFecha = new Map(
            registros.map(r => [r.periodo, r])
        );

        const celdas = mesesAnuales.map((_, i) => {

            const mes = String(i + 1).padStart(2, "0");

            const actual = porFecha.get(`${anio}-${mes}-01`);
            const previo = porFecha.get(`${anio-1}-${mes}-01`);

            let valor = null;

            if (actual) {
                if (esTransferencias(id) || id === "supermercados_catamarca") {
                    valor = actual.variacion_interanual;
                } else if (id === "ucii") {
                    valor = actual.nivel_general;
                } else if (Number.isFinite(actual.variacion_interanual)) {
                    valor = actual.variacion_interanual;
                } else {
                    valor = comparar(actual.original, previo?.original);
                }
            }

            const clase = !Number.isFinite(valor) ? "sin-dato" :
                valor < 0 ? "celda-negativa" :
                valor > 0 ? "celda-positiva" : "celda-cero";

            const texto = Number.isFinite(valor)
                ? valor.toLocaleString("es-AR", {
                    minimumFractionDigits: 1,
                    maximumFractionDigits: 1
                }) + "%"
                : "&mdash;";

            return `<td class="${clase}">${texto}</td>`;

        }).join("");

        return `<tr>
            <td>${categoria}</td>
            <th scope="row">${nombre}</th>
            ${celdas}
        </tr>`;

    }).join("");

    $("tabla-anual").innerHTML = `
        <table class="annual-table">
            <thead>
                <tr>
                    <th>Categoria</th>
                    <th>Indicador</th>
                    ${mesesAnuales.map(m => `<th>${m}</th>`).join("")}
                </tr>
            </thead>
            <tbody>${cuerpo}</tbody>
        </table>`;
}

function imagenGrafico() {

    if (!chart) {
        return Promise.reject(new Error("Grafico no disponible"));
    }

    const original = $("grafico");
    const copia = document.createElement("canvas");

    copia.width = Math.max(1600, original.width);

    const alto = Math.round(
        original.height * copia.width / original.width
    );

    copia.height = alto + 180;

    const ctx = copia.getContext("2d");

    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, copia.width, copia.height);

    ctx.fillStyle = "#142e49";
    ctx.font = "bold 36px Arial";

    ctx.fillText(
        $("titulo-indicador").textContent,
        30, 48, copia.width - 60
    );

    ctx.font = "24px Arial";

    ctx.fillText(
        label($("serie").value),
        30, 86, copia.width - 60
    );

    ctx.drawImage(original, 0, 105, copia.width, alto);

    ctx.font = "20px Arial";
    ctx.fillStyle = "#607088";

    const desde = fecha(serieVisible[0].periodo);
    const hasta = fecha(serieVisible.at(-1).periodo);

    ctx.fillText(
        `${desde} - ${hasta} | Fuente: ${esTransferencias($("indicador").value) ? "DNAP / Politikon / INDEC" : esCombustibles($("indicador").value) ? "Politikon Chaco / Energia" : "INDEC"} | Elaboracion propia`,
        30, copia.height - 25, copia.width - 60
    );

    return new Promise((resolve, reject) => {
        copia.toBlob(blob =>
            blob ? resolve(blob) :
            reject(new Error("No se pudo generar PNG")),
            "image/png"
        );
    });
}

$("copiar-grafico").onclick = async () => {
    try {

        if (!navigator.clipboard?.write ||
            typeof ClipboardItem === "undefined") {
            throw new Error("Portapapeles no compatible");
        }

        const item = new ClipboardItem({
            "image/png": imagenGrafico()
        });

        await navigator.clipboard.write([item]);

        $("estado-exportacion").textContent =
            "Grafico copiado. Podes pegarlo en Word con Ctrl+V.";

    } catch (error) {

        $("estado-exportacion").textContent =
            "No se pudo copiar. Utiliza Descargar PNG.";
    }
};

$("descargar-grafico").onclick = async () => {

    try {

        const blob = await imagenGrafico();
        const url = URL.createObjectURL(blob);

        const a = document.createElement("a");
        a.href = url;
        a.download = `${$("indicador").value}_${$("serie").value}.png`;
        a.click();

        setTimeout(() => URL.revokeObjectURL(url), 1000);

        $("estado-exportacion").textContent =
            "Grafico PNG descargado.";

    } catch (error) {

        $("estado-exportacion").textContent = error.message;
    }
};
