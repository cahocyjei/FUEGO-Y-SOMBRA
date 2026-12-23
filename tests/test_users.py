import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from app.core.security import AuthenticatedUser, decode_token, get_current_user
from app.db.dependencies import get_db
from app.main import app
from app.services.passwords import hash_password, verify_password


class UserApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        self.connection = Mock()
        self.cursor = self.connection.cursor.return_value
        app.dependency_overrides[get_db] = lambda: self.connection

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    def test_registration_hashes_password_and_saves_related_profile(self) -> None:
        self.cursor.fetchone.side_effect = [None, (27,)]
        response = self.client.post(
            "/api/v1/usuarios/registro",
            json={
                "nombre_usuario": "ana_27",
                "email": "ana@example.com",
                "password": "contrasena-segura",
                "datos_usuario": {
                    "nombre": "Ana",
                    "documento": "12345",
                    "telefono": "555-0101",
                    "fecha_nacimiento": "1995-04-12",
                    "direccion": "Calle 1",
                    "pais": "Colombia",
                    "ciudad": "Bogota",
                    "departamento": "Cundinamarca",
                },
            },
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["idUsuario"], 27)
        self.assertEqual(response.json()["datos_usuario"]["nombre"], "Ana")
        self.assertNotIn("password", response.json())
        self.assertNotIn("password_hash", response.json())

        insert_user_call = self.cursor.execute.call_args_list[1]
        self.assertNotEqual(
            insert_user_call.args[1][2],
            "contrasena-segura",
        )
        self.assertTrue(insert_user_call.args[1][2].startswith("$argon2"))
        self.assertEqual(self.cursor.execute.call_count, 4)
        self.connection.commit.assert_called_once_with()

    def test_registration_rejects_duplicate_username_or_email(self) -> None:
        self.cursor.fetchone.return_value = (1,)
        response = self.client.post(
            "/api/v1/usuarios/registro",
            json={
                "nombre_usuario": "ana_27",
                "email": "ana@example.com",
                "password": "contrasena-segura",
            },
        )

        self.assertEqual(response.status_code, 409)
        self.connection.commit.assert_not_called()

    def test_update_user_data_for_user_id_two(self) -> None:
        self.cursor.fetchone.return_value = (2,)
        app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
            idUsuario=2,
            role="customer",
        )
        response = self.client.patch(
            "/api/v1/usuarios/2/datos",
            json={
                "nombre": "Camilo Andres Cabarcas",
                "documento": "1142921658",
                "telefono": "3004342281",
                "fecha_nacimiento": "2008-11-22",
                "direccion": "Luis Carlos Galan",
                "pais": "Colombia",
                "ciudad": "Cartagena",
                "departamento": "Bolivar",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["idUsuario"], 2)
        self.assertEqual(
            response.json()["datos_usuario"]["fecha_nacimiento"],
            "2008-11-22",
        )
        self.assertIn("ON CONFLICT (idUsuario) DO UPDATE", self.cursor.execute.call_args_list[1].args[0])
        self.connection.commit.assert_called_once_with()

    def test_update_user_data_rejects_unknown_user(self) -> None:
        self.cursor.fetchone.return_value = None
        app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
            idUsuario=2,
            role="customer",
        )
        response = self.client.patch(
            "/api/v1/usuarios/2/datos",
            json={
                "nombre": "Camilo Andres Cabarcas",
                "documento": "1142921658",
                "telefono": "3004342281",
                "fecha_nacimiento": "2008-11-22",
                "direccion": "Luis Carlos Galan",
                "pais": "Colombia",
                "ciudad": "Cartagena",
                "departamento": "Bolivar",
            },
        )

        self.assertEqual(response.status_code, 404)
        self.connection.commit.assert_not_called()

    def test_update_user_data_for_another_user_is_forbidden(self) -> None:
        app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
            idUsuario=1,
            role="customer",
        )
        response = self.client.patch(
            "/api/v1/usuarios/2/datos",
            json={
                "nombre": "Camilo Andres Cabarcas",
                "documento": "1142921658",
                "telefono": "3004342281",
                "fecha_nacimiento": "2008-11-22",
                "direccion": "Luis Carlos Galan",
                "pais": "Colombia",
                "ciudad": "Cartagena",
                "departamento": "Bolivar",
            },
        )

        self.assertEqual(response.status_code, 403)
        self.cursor.execute.assert_not_called()
        self.connection.commit.assert_not_called()

    @patch("app.api.v1.endpoints.users.verify_password", return_value=True)
    def test_login_returns_user_without_password_hash(
        self, verify_password_mock: Mock
    ) -> None:
        self.cursor.fetchone.return_value = (
            27,
            "ana_27",
            "ana@example.com",
            "stored-password-hash",
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
        )
        response = self.client.post(
            "/api/v1/usuarios/login",
            json={"nombre_usuario": "ana_27", "password": "contrasena-segura"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["nombre_usuario"], "ana_27")
        self.assertNotIn("password_hash", response.json())
        verify_password_mock.assert_called_once_with(
            "contrasena-segura",
            "stored-password-hash",
        )

    @patch("app.api.v1.endpoints.users.verify_password", return_value=False)
    def test_login_rejects_invalid_password(
        self, verify_password_mock: Mock
    ) -> None:
        self.cursor.fetchone.return_value = (
            27,
            "ana_27",
            "ana@example.com",
            "stored-password-hash",
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
        )
        response = self.client.post(
            "/api/v1/usuarios/login",
            json={"nombre_usuario": "ana_27", "password": "incorrecta"},
        )

        self.assertEqual(response.status_code, 401)
        verify_password_mock.assert_called_once_with(
            "incorrecta",
            "stored-password-hash",
        )

    def test_password_hash_verifies_only_the_original_password(self) -> None:
        stored_hash = hash_password("contrasena-segura")

        self.assertTrue(verify_password("contrasena-segura", stored_hash))
        self.assertFalse(verify_password("otra-contrasena", stored_hash))

    def test_unknown_password_hash_format_is_rejected_without_crashing(self) -> None:
        self.assertFalse(verify_password("w1914jjj", "old-unsupported-password-hash"))

    def test_login_rejects_unknown_password_hash_with_unauthorized(self) -> None:
        self.cursor.fetchone.return_value = (
            27,
            "ana_27",
            "ana@example.com",
            "old-unsupported-password-hash",
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            "customer",
        )

        response = self.client.post(
            "/api/v1/usuarios/login",
            json={"nombre_usuario": "ana_27", "password": "contrasena-segura"},
        )

        self.assertEqual(response.status_code, 401)

    @patch(
        "app.api.v1.endpoints.password_recovery._send_reset_email",
        return_value=None,
    )
    def test_password_recovery_returns_generic_response_and_creates_token(
        self, send_reset_email_mock: Mock
    ) -> None:
        self.cursor.fetchone.return_value = (27,)

        response = self.client.post(
            "/api/v1/usuarios/recuperar-password",
            json={"email": "ana@example.com"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Si el correo existe", response.json()["message"])
        self.connection.commit.assert_called_once_with()
        send_reset_email_mock.assert_called_once()

    def test_password_recovery_does_not_disclose_unknown_email(self) -> None:
        self.cursor.fetchone.return_value = None

        response = self.client.post(
            "/api/v1/usuarios/password-recovery/request",
            json={"email": "desconocido@example.com"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Si el correo existe", response.json()["message"])
        self.connection.commit.assert_not_called()

    def test_password_reset_rejects_invalid_or_expired_token(self) -> None:
        self.cursor.fetchone.return_value = None

        response = self.client.post(
            "/api/v1/usuarios/restablecer-password",
            json={
                "token": "x" * 32,
                "new_password": "nueva-contrasena-segura",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.connection.commit.assert_not_called()

    def test_password_reset_updates_password_and_revokes_sessions(self) -> None:
        self.cursor.fetchone.return_value = (41, 27)

        response = self.client.post(
            "/api/v1/usuarios/password-recovery/confirm",
            json={
                "token": "x" * 32,
                "new_password": "nueva-contrasena-segura",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["message"],
            "Contraseña restablecida correctamente",
        )
        executed_sql = "\n".join(
            call.args[0] for call in self.cursor.execute.call_args_list
        )
        self.assertIn("UPDATE Usuario", executed_sql)
        self.assertIn("UPDATE RefreshToken", executed_sql)
        self.connection.commit.assert_called_once_with()

    @patch("app.api.v1.endpoints.users.verify_password", return_value=True)
    def test_login_maps_legacy_superadmin_role_to_admin(
        self, verify_password_mock: Mock
    ) -> None:
        self.cursor.fetchone.return_value = (
            27,
            "FStroyka",
            "admin@example.com",
            "stored-password-hash",
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            "SUPER-ADMIN",
        )

        response = self.client.post(
            "/api/v1/usuarios/login",
            json={"nombre_usuario": "FStroyka", "password": "contrasena-segura"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["role"], "admin")
        claims = decode_token(response.json()["access_token"])
        self.assertEqual(claims["role"], "admin")
        verify_password_mock.assert_called_once()

    @patch("app.api.v1.endpoints.users.verify_password", return_value=True)
    def test_admin_creation_accepts_access_token_from_login(
        self, verify_password_mock: Mock
    ) -> None:
        self.cursor.fetchone.side_effect = [
            (
                27,
                "FStroyka",
                "admin@example.com",
                "stored-password-hash",
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                "SUPER-ADMIN",
            ),
            None,
            (28,),
        ]
        login_response = self.client.post(
            "/api/v1/usuarios/login",
            json={"nombre_usuario": "FStroyka", "password": "contrasena-segura"},
        )

        response = self.client.post(
            "/api/v1/usuarios/admin",
            headers={
                "Authorization": f"Bearer {login_response.json()['access_token']}"
            },
            json={
                "nombre_usuario": "admin_28",
                "email": "admin28@example.com",
                "password": "contrasena-segura",
            },
        )

        self.assertEqual(login_response.status_code, 200)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["role"], "admin")
        verify_password_mock.assert_called_once()
