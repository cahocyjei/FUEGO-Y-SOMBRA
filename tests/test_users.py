import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from app.core.security import AuthenticatedUser, create_access_token
from app.db.dependencies import authenticate, get_db
from app.main import app
from app.services.errors import ConflictError
from app.services.passwords import hash_password, verify_password


class UserApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        self.connection = Mock()
        self.cursor = self.connection.cursor.return_value
        app.dependency_overrides[get_db] = lambda: self.connection
        app.dependency_overrides[authenticate] = lambda: AuthenticatedUser(
            idUsuario=1,
            nombre_usuario="FStroyka",
            role="admin",
            permissions=("GESTIONAR_USUARIOS", "ACTUALIZAR"),
        )

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    def test_registration_delegates_to_user_service(self) -> None:
        user = {
            "idUsuario": 27,
            "nombre_usuario": "ana_27",
            "email": "ana@example.com",
            "role": "customer",
            "permissions": ["CREAR_PEDIDO", "LEER_MENU"],
            "datos_usuario": None,
        }
        with patch(
            "app.api.v1.endpoints.users.UserService.register",
            return_value=user,
        ) as register:
            response = self.client.post(
                "/api/v1/usuarios/registro",
                json={
                    "nombre_usuario": "ana_27",
                    "email": "ana@example.com",
                    "password": "contrasena-segura",
                },
            )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json(),
            {
                **user,
                "access_token": None,
                "refresh_token": None,
            },
        )
        register.assert_called_once()

    def test_login_returns_permissions_from_user_service(self) -> None:
        result = {
            "idUsuario": 27,
            "nombre_usuario": "ana_27",
            "email": "ana@example.com",
            "role": "customer",
            "permissions": ["CREAR_PEDIDO", "LEER_MENU"],
            "datos_usuario": None,
            "access_token": "access-token",
            "refresh_token": "refresh-token",
        }
        with patch(
            "app.api.v1.endpoints.users.UserService.login",
            return_value=result,
        ) as login:
            response = self.client.post(
                "/api/v1/usuarios/login",
                json={
                    "nombre_usuario": "ana_27",
                    "password": "contrasena-segura",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["permissions"], result["permissions"])
        login.assert_called_once()

    def test_service_conflict_is_returned_as_http_conflict(self) -> None:
        with patch(
            "app.api.v1.endpoints.users.UserService.register",
            side_effect=ConflictError("El usuario ya existe"),
        ):
            response = self.client.post(
                "/api/v1/usuarios/registro",
                json={
                    "nombre_usuario": "ana_27",
                    "email": "ana@example.com",
                    "password": "contrasena-segura",
                },
            )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"], "El usuario ya existe")

    def test_permission_protected_endpoint_uses_permissions_from_database(self) -> None:
        app.dependency_overrides.pop(authenticate)
        self.cursor.fetchone.return_value = (
            27,
            "staff_27",
            ["staff"],
            ["LEER"],
        )
        self.cursor.fetchall.return_value = []
        token, _ = create_access_token(27, "customer")

        response = self.client.get(
            "/api/v1/inventario/",
            headers={"Authorization": f"Bearer {token}"},
        )

        self.assertEqual(response.status_code, 200)
        executed_sql = "\n".join(
            call.args[0] for call in self.cursor.execute.call_args_list
        )
        self.assertIn("RolPermiso", executed_sql)

    def test_admin_role_does_not_bypass_missing_database_permission(self) -> None:
        app.dependency_overrides.pop(authenticate)
        self.cursor.fetchone.return_value = (
            27,
            "admin_27",
            ["admin"],
            [],
        )
        token, _ = create_access_token(27, "admin")

        response = self.client.get(
            "/api/v1/inventario/",
            headers={"Authorization": f"Bearer {token}"},
        )

        self.assertEqual(response.status_code, 403)
        self.cursor.fetchall.assert_not_called()

    def test_password_hash_verifies_only_the_original_password(self) -> None:
        stored_hash = hash_password("contrasena-segura")

        self.assertTrue(verify_password("contrasena-segura", stored_hash))
        self.assertFalse(verify_password("otra-contrasena", stored_hash))

    def test_unknown_password_hash_format_is_rejected_without_crashing(self) -> None:
        self.assertFalse(verify_password("w1914jjj", "old-unsupported-password-hash"))
