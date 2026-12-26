import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.db import migrations


class MigrationRunnerTests(unittest.TestCase):
    def test_pasta_base_upgrade_preserves_legacy_columns_and_guards_missing_refs(
        self,
    ) -> None:
        repository_root = Path(__file__).resolve().parents[1]
        schema_sql = (repository_root / "schema_neon.sql").read_text(
            encoding="utf-8"
        )
        pasta_base_migration = (
            repository_root / "migrations" / "003_pasta_base.sql"
        ).read_text(encoding="utf-8")

        self.assertNotIn("DROP COLUMN", schema_sql.upper())
        self.assertNotIn("DROP COLUMN", pasta_base_migration.upper())
        self.assertIn("RAISE EXCEPTION", pasta_base_migration)

    def test_pasta_base_recipe_migration_persists_quantities_and_results(self) -> None:
        repository_root = Path(__file__).resolve().parents[1]
        migration = (
            repository_root / "migrations" / "004_pasta_base_recipe.sql"
        ).read_text(encoding="utf-8")
        schema_sql = (repository_root / "schema_neon.sql").read_text(
            encoding="utf-8"
        )

        for column in (
            "cantidad_tomate",
            "cantidad_aceite",
            "cantidad_azucar",
            "cantidad_sal",
            "cantidad_oregano",
            "cantidad_ajo",
            "peso_total",
            "precio_total",
        ):
            self.assertIn(column, migration)
            self.assertIn(column, schema_sql)

    def test_applies_unapplied_migrations_in_filename_order(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            migration_dir = Path(directory)
            (migration_dir / "002_second.sql").write_text(
                "SELECT 'second migration';", encoding="utf-8"
            )
            (migration_dir / "001_first.sql").write_text(
                "SELECT 'first migration';", encoding="utf-8"
            )
            connection = MagicMock()
            connection.execute.return_value.fetchall.return_value = []

            with patch.object(migrations, "MIGRATIONS_DIR", migration_dir):
                migrations.apply_migrations(connection)

        executed_sql = [
            call.args[0] for call in connection.execute.call_args_list
        ]
        self.assertLess(
            executed_sql.index("SELECT 'first migration';"),
            executed_sql.index("SELECT 'second migration';"),
        )
        self.assertEqual(
            [
                call.args[1]
                for call in connection.execute.call_args_list
                if "INSERT INTO schema_migrations" in call.args[0]
            ],
            [("001_first.sql",), ("002_second.sql",)],
        )
        connection.transaction.assert_called_once_with()

    def test_skips_migrations_already_recorded(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            migration_dir = Path(directory)
            (migration_dir / "001_first.sql").write_text(
                "SELECT 'already applied';", encoding="utf-8"
            )
            connection = MagicMock()
            connection.execute.return_value.fetchall.return_value = [
                ("001_first.sql",)
            ]

            with patch.object(migrations, "MIGRATIONS_DIR", migration_dir):
                migrations.apply_migrations(connection)

        executed_sql = [
            call.args[0] for call in connection.execute.call_args_list
        ]
        self.assertNotIn("SELECT 'already applied';", executed_sql)
        self.assertFalse(
            any("INSERT INTO schema_migrations" in sql for sql in executed_sql)
        )
