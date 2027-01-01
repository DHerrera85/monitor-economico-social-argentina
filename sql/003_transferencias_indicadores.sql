CREATE OR REPLACE VIEW public.transferencias_automaticas_indicadores AS
WITH base AS (
    SELECT periodo, 'Nacion' AS jurisdiccion,
           nacion_millones AS nominal, ipc_indice
    FROM public.transferencias_automaticas_mensual
    WHERE nacion_millones IS NOT NULL

    UNION ALL

    SELECT periodo, 'Catamarca',
           catamarca_millones, ipc_indice
    FROM public.transferencias_automaticas_mensual
    WHERE catamarca_millones IS NOT NULL
),
serie AS (
    SELECT *,
        nominal * 100 / ipc_indice AS real_dic2016,
        CASE WHEN COUNT(*) OVER w = EXTRACT(MONTH FROM periodo)
             THEN SUM(nominal) OVER w END AS acumulado_nominal,
        CASE WHEN COUNT(ipc_indice) OVER w = EXTRACT(MONTH FROM periodo)
             THEN SUM(nominal * 100 / ipc_indice) OVER w
             END AS acumulado_real
    FROM base
    WINDOW w AS (
        PARTITION BY jurisdiccion, EXTRACT(YEAR FROM periodo)
        ORDER BY periodo ROWS UNBOUNDED PRECEDING
    )
)
SELECT a.*,
    (a.nominal / NULLIF(b.nominal, 0) - 1) * 100 AS nominal_ia,
    (a.real_dic2016 / NULLIF(b.real_dic2016, 0) - 1) * 100 AS real_ia,
    (a.real_dic2016 / NULLIF(m.real_dic2016, 0) - 1) * 100 AS real_im,
    (a.acumulado_real / NULLIF(b.acumulado_real, 0) - 1) * 100
        AS real_acumulada
FROM serie a
LEFT JOIN serie b
    ON b.jurisdiccion = a.jurisdiccion
    AND b.periodo = a.periodo - INTERVAL '1 year'
LEFT JOIN serie m
    ON m.jurisdiccion = a.jurisdiccion
    AND m.periodo = a.periodo - INTERVAL '1 month';
