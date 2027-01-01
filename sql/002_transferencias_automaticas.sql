CREATE TABLE IF NOT EXISTS transferencias_automaticas_mensual (
    periodo DATE PRIMARY KEY,
    nacion_millones NUMERIC(18,4),
    catamarca_millones NUMERIC(18,4),
    ipc_indice NUMERIC(18,6),
    actualizado_en TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    CHECK (EXTRACT(DAY FROM periodo) = 1),
    CHECK (nacion_millones >= 0),
    CHECK (catamarca_millones >= 0),
    CHECK (catamarca_millones <= nacion_millones),
    CHECK (ipc_indice > 0)
);
