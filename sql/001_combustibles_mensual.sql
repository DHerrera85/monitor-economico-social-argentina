CREATE TABLE IF NOT EXISTS public.combustibles_mensual (
    periodo DATE NOT NULL,
    jurisdiccion TEXT NOT NULL,
    volumen_m3 NUMERIC(18,3) NOT NULL CHECK (volumen_m3 >= 0),
    variacion_ia NUMERIC(12,8),
    variacion_im_registrada NUMERIC(12,8),
    acumulado_m3_publicado NUMERIC(18,3),
    acumulado_ia NUMERIC(12,8),
    fuente TEXT NOT NULL,
    actualizado_en TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (periodo, jurisdiccion),
    CHECK (EXTRACT(DAY FROM periodo) = 1)
);
