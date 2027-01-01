ALTER TABLE PastaBase
    ADD COLUMN IF NOT EXISTS list_items JSONB;

DO $migration$
DECLARE
    has_missing_price BOOLEAN;
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'pastabase'
          AND column_name = 'tomate'
    ) THEN
        EXECUTE $sql$
            SELECT EXISTS (
                SELECT 1
                FROM PastaBase AS pasta_base
                CROSS JOIN LATERAL (
                    VALUES
                        (pasta_base.tomate, pasta_base.cantidad_tomate),
                        (pasta_base.aceite, pasta_base.cantidad_aceite),
                        (pasta_base.azucar, pasta_base.cantidad_azucar),
                        (pasta_base.sal, pasta_base.cantidad_sal),
                        (pasta_base.oregano, pasta_base.cantidad_oregano),
                        (pasta_base.ajo, pasta_base.cantidad_ajo)
                ) AS item(id_producto, cantidad)
                LEFT JOIN LATERAL (
                    SELECT precio.idPrecio
                    FROM Precio AS precio
                    WHERE precio.idProducto = item.id_producto
                      AND precio.estado = TRUE
                    ORDER BY precio.fecha DESC, precio.idPrecio DESC
                    LIMIT 1
                ) AS precio ON TRUE
                WHERE precio.idPrecio IS NULL
            )
        $sql$ INTO has_missing_price;

        IF has_missing_price THEN
            RAISE EXCEPTION
                'Migration 005_pasta_base_list_items requires an active price for every legacy pasta-base product';
        END IF;

        EXECUTE $sql$
            WITH item_data AS (
                SELECT
                    pasta_base.idPastaBase,
                    item.position,
                    producto.nombre,
                    item.cantidad,
                    precio.idPrecio,
                    precio.precioGr
                FROM PastaBase AS pasta_base
                CROSS JOIN LATERAL (
                    VALUES
                        (1, pasta_base.tomate, pasta_base.cantidad_tomate),
                        (2, pasta_base.aceite, pasta_base.cantidad_aceite),
                        (3, pasta_base.azucar, pasta_base.cantidad_azucar),
                        (4, pasta_base.sal, pasta_base.cantidad_sal),
                        (5, pasta_base.oregano, pasta_base.cantidad_oregano),
                        (6, pasta_base.ajo, pasta_base.cantidad_ajo)
                ) AS item(position, id_producto, cantidad)
                JOIN Producto AS producto
                    ON producto.idProducto = item.id_producto
                JOIN LATERAL (
                    SELECT precio.idPrecio, precio.precioGr
                    FROM Precio AS precio
                    WHERE precio.idProducto = item.id_producto
                      AND precio.estado = TRUE
                    ORDER BY precio.fecha DESC, precio.idPrecio DESC
                    LIMIT 1
                ) AS precio ON TRUE
            ),
            aggregated_items AS (
                SELECT
                    idPastaBase,
                    jsonb_agg(
                        jsonb_build_object(
                            'idPrecio', idPrecio,
                            'producto', nombre,
                            'cantidad', cantidad,
                            'total', cantidad * precioGr
                        )
                        ORDER BY position
                    ) AS list_items
                FROM item_data
                GROUP BY idPastaBase
            )
            UPDATE PastaBase AS pasta_base
            SET list_items = aggregated_items.list_items
            FROM aggregated_items
            WHERE pasta_base.idPastaBase = aggregated_items.idPastaBase
        $sql$;
    END IF;
END
$migration$;

UPDATE PastaBase
SET list_items = '[]'::jsonb
WHERE list_items IS NULL;

ALTER TABLE PastaBase
    ALTER COLUMN list_items SET DEFAULT '[]'::jsonb,
    ALTER COLUMN list_items SET NOT NULL;

DO $migration$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'ck_pastabase_listitems'
          AND conrelid = 'pastabase'::regclass
    ) THEN
        ALTER TABLE PastaBase
            ADD CONSTRAINT CK_PastaBase_ListItems
            CHECK (jsonb_typeof(list_items) = 'array');
    END IF;
END
$migration$;

ALTER TABLE PastaBase
    DROP COLUMN IF EXISTS tomate,
    DROP COLUMN IF EXISTS aceite,
    DROP COLUMN IF EXISTS azucar,
    DROP COLUMN IF EXISTS sal,
    DROP COLUMN IF EXISTS oregano,
    DROP COLUMN IF EXISTS ajo,
    DROP COLUMN IF EXISTS cantidad_tomate,
    DROP COLUMN IF EXISTS cantidad_aceite,
    DROP COLUMN IF EXISTS cantidad_azucar,
    DROP COLUMN IF EXISTS cantidad_sal,
    DROP COLUMN IF EXISTS cantidad_oregano,
    DROP COLUMN IF EXISTS cantidad_ajo,
    DROP COLUMN IF EXISTS peso_total,
    DROP COLUMN IF EXISTS precio_total;
