import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from app.db.init import initialize_database, seed_roles_permissions_and_superadmin
from app.main import app


class DatabaseInitializationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.connection = Mock()
        self.cursor = self.connection.cursor.return_value
        self.cursor.rowcount = 1

    def test_existing_superadmin_keeps_password_and_gets_only_admin_role(self) -> None:
        self.cursor.fetchone.side_effect = [(77,)]

        seed_roles_permissions_and_superadmin(self.connection)

        executed_sql = "\n".join(
            call.args[0] for call in self.cursor.execute.call_args_list
        )
        self.assertIn("DELETE FROM UsuarioRol WHERE idUsuario = %s", executed_sql)
        self.assertNotIn("UPDATE Usuario", executed_sql)
        role_insert = next(
            call
            for call in self.cursor.execute.call_args_list
            if "INSERT INTO UsuarioRol (idUsuario, idRol)" in call.args[0]
        )
        self.assertEqual(role_insert.args[1], (77, "admin"))
        self.connection.commit.assert_called_once_with()

    @patch("app.db.init.hash_password", return_value="hashed-initial-password")
    @patch("app.db.init.SUPER_ADMIN_INITIAL_PASSWORD", "configured-initial-password")
    def test_missing_superadmin_is_created_with_admin_role(
        self, hash_password_mock: Mock
    ) -> None:
        self.cursor.fetchone.side_effect = [None, (77,)]

        seed_roles_permissions_and_superadmin(self.connection)

        insert_user_call = next(
            call
            for call in self.cursor.execute.call_args_list
            if "INSERT INTO Usuario (nombre_usuario" in call.args[0]
        )
        self.assertEqual(
            insert_user_call.args[1],
            (
                "FStroyka",
                "superadmin@fuegoysombra.local",
                "hashed-initial-password",
            ),
        )
        hash_password_mock.assert_called_once_with("configured-initial-password")
        role_insert = next(
            call
            for call in self.cursor.execute.call_args_list
            if "INSERT INTO UsuarioRol (idUsuario, idRol)" in call.args[0]
        )
        self.assertEqual(role_insert.args[1], (77, "admin"))
        self.connection.commit.assert_called_once_with()

    @patch("app.db.init.SUPER_ADMIN_INITIAL_PASSWORD", None)
    def test_missing_initial_password_prevents_admin_creation(self) -> None:
        self.cursor.fetchone.side_effect = [None]

        with self.assertRaisesRegex(
            RuntimeError, "SUPER_ADMIN_INITIAL_PASSWORD must be set"
        ):
            seed_roles_permissions_and_superadmin(self.connection)

        self.assertFalse(
            any(
                "INSERT INTO Usuario (nombre_usuario" in call.args[0]
                for call in self.cursor.execute.call_args_list
            )
        )
        self.connection.commit.assert_not_called()

    def test_database_initialization_runs_migrations_after_schema_setup(self) -> None:
        with (
            patch("app.db.init.get_connection", return_value=self.connection),
            patch("app.db.init.initialize_schema") as initialize_schema,
            patch("app.db.init.apply_migrations") as apply_migrations,
            patch(
                "app.db.init.seed_roles_permissions_and_superadmin"
            ) as seed_roles,
        ):
            initialize_database()

        initialize_schema.assert_called_once_with(self.connection)
        apply_migrations.assert_called_once_with(self.connection)
        seed_roles.assert_called_once_with(self.connection)
        self.connection.close.assert_called_once_with()

    @patch("app.main.initialize_database")
    def test_application_initializes_database_on_startup(
        self, initialize_database_mock: Mock
    ) -> None:
        with TestClient(app) as client:
            response = client.get("/health")

        self.assertEqual(response.status_code, 200)
        initialize_database_mock.assert_called_once_with()
