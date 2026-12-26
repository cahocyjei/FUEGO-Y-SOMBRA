ALTER TABLE PastaBase
    ADD COLUMN IF NOT EXISTS cantidad_tomate INTEGER,
    ADD COLUMN IF NOT EXISTS cantidad_aceite INTEGER,
    ADD COLUMN IF NOT EXISTS cantidad_azucar INTEGER,
    ADD COLUMN IF NOT EXISTS cantidad_sal INTEGER,
    ADD COLUMN IF NOT EXISTS cantidad_oregano INTEGER,
    ADD COLUMN IF NOT EXISTS cantidad_ajo INTEGER,
    ADD COLUMN IF NOT EXISTS peso_total INTEGER,
    ADD COLUMN IF NOT EXISTS precio_total NUMERIC(14, 4);

UPDATE PastaBase
SET
    cantidad_tomate = COALESCE(cantidad_tomate, 0),
    cantidad_aceite = COALESCE(cantidad_aceite, 0),
    cantidad_azucar = COALESCE(cantidad_azucar, 0),
    cantidad_sal = COALESCE(cantidad_sal, 0),
    cantidad_oregano = COALESCE(cantidad_oregano, 0),
    cantidad_ajo = COALESCE(cantidad_ajo, 0),
    peso_total = COALESCE(peso_total, 0),
    precio_total = COALESCE(precio_total, 0);

ALTER TABLE PastaBase
    ALTER COLUMN cantidad_tomate SET DEFAULT 0,
    ALTER COLUMN cantidad_aceite SET DEFAULT 0,
    ALTER COLUMN cantidad_azucar SET DEFAULT 0,
    ALTER COLUMN cantidad_sal SET DEFAULT 0,
    ALTER COLUMN cantidad_oregano SET DEFAULT 0,
    ALTER COLUMN cantidad_ajo SET DEFAULT 0,
    ALTER COLUMN peso_total SET DEFAULT 0,
    ALTER COLUMN precio_total SET DEFAULT 0,
    ALTER COLUMN cantidad_tomate SET NOT NULL,
    ALTER COLUMN cantidad_aceite SET NOT NULL,
    ALTER COLUMN cantidad_azucar SET NOT NULL,
    ALTER COLUMN cantidad_sal SET NOT NULL,
    ALTER COLUMN cantidad_oregano SET NOT NULL,
    ALTER COLUMN cantidad_ajo SET NOT NULL,
    ALTER COLUMN peso_total SET NOT NULL,
    ALTER COLUMN precio_total SET NOT NULL;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_pastabase_recipe_nonnegative'
          AND conrelid = 'pastabase'::regclass
    ) THEN
        ALTER TABLE PastaBase ADD CONSTRAINT CHK_PastaBase_Recipe_NonNegative
            CHECK (
                cantidad_tomate >= 0
                AND cantidad_aceite >= 0
                AND cantidad_azucar >= 0
                AND cantidad_sal >= 0
                AND cantidad_oregano >= 0
                AND cantidad_ajo >= 0
                AND peso_total >= 0
                AND precio_total >= 0
            );
    END IF;
END
$$;
