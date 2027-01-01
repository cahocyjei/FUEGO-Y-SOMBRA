from pathlib import Path

import psycopg


MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "migrations"
MIGRATION_LOCK_ID = 427531908
LEGACY_PASTA_BASE_MIGRATIONS = {
    "003_pasta_base.sql",
    "004_pasta_base_recipe.sql",
}


def apply_migrations(connection: psycopg.Connection) -> None:
    with connection.transaction():
        connection.execute(
            "SELECT pg_advisory_xact_lock(%s)",
            (MIGRATION_LOCK_ID,),
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor = connection.execute(
            "SELECT version FROM schema_migrations"
        )
        applied_versions = {row[0] for row in cursor.fetchall()}
        migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
        has_list_items = False
        if any(
            migration_file.name in LEGACY_PASTA_BASE_MIGRATIONS
            and migration_file.name not in applied_versions
            for migration_file in migration_files
        ):
            result = connection.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM information_schema.columns
                    WHERE table_schema = current_schema()
                      AND table_name = 'pastabase'
                      AND column_name = 'list_items'
                )
                """
            ).fetchone()
            has_list_items = bool(result and result[0])

        for migration_file in migration_files:
            if migration_file.name in applied_versions:
                continue

            if (
                has_list_items
                and migration_file.name in LEGACY_PASTA_BASE_MIGRATIONS
            ):
                connection.execute(
                    "INSERT INTO schema_migrations (version) VALUES (%s)",
                    (migration_file.name,),
                )
                continue

            connection.execute(migration_file.read_text(encoding="utf-8"))
            connection.execute(
                "INSERT INTO schema_migrations (version) VALUES (%s)",
                (migration_file.name,),
            )
