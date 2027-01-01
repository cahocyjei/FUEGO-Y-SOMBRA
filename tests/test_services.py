import unittest
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import Mock, patch

from app.repositories.roles import UserAccess
from app.repositories.base import Resource
from app.repositories.pasta_base import ProductPrice
from app.schemas.orders import PedidoCreate, PedidoItem
from app.schemas.pasta_base import PastaBaseCreate, PastaBaseUpdate
from app.schemas.users import (
    UserCreate,
    UserLogin,
)
from app.services.errors import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.services.orders import OrderService
from app.services.pasta_base import PastaBaseService
from app.services.password_recovery import PasswordRecoveryService
from app.services.resources import ResourceService
from app.services.users import UserService


class UserServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.connection = Mock()

    def test_registration_assigns_role_and_returns_its_database_permissions(self) -> None:
        access = UserAccess(
            idUsuario=27,
            nombre_usuario="ana_27",
            role="customer",
            permissions=("CREAR_PEDIDO", "LEER_MENU"),
        )
        with (
            patch("app.services.users.UserRepository") as user_repository,
            patch("app.services.users.RoleRepository") as role_repository,
        ):
            user_repository.return_value.exists_by_username_or_email.return_value = (
                False
            )
            user_repository.return_value.create_user.return_value = 27
            role_repository.return_value.assign_role.return_value = True
            role_repository.return_value.get_user_access.return_value = access

            result = UserService(self.connection).register(
                UserCreate(
                    nombre_usuario="ana_27",
                    email="ana@example.com",
                    password="contrasena-segura",
                )
            )

        self.assertEqual(result["permissions"], ["CREAR_PEDIDO", "LEER_MENU"])
        role_repository.return_value.assign_role.assert_called_once_with(
            27, "customer"
        )
        self.connection.commit.assert_called_once_with()

    @patch("app.services.users.create_refresh_token")
    @patch("app.services.users.create_access_token")
    @patch("app.services.users.verify_password", return_value=True)
    def test_login_uses_permissions_loaded_from_role_repository(
        self,
        verify_password: Mock,
        create_access_token: Mock,
        create_refresh_token: Mock,
    ) -> None:
        expires_at = datetime.now(timezone.utc)
        access = UserAccess(
            idUsuario=27,
            nombre_usuario="ana_27",
            role="staff",
            permissions=("ACTUALIZAR_ESTADO", "VER_PEDIDOS"),
        )
        record = {
            "idUsuario": 27,
            "nombre_usuario": "ana_27",
            "email": "ana@example.com",
            "password_hash": "stored-hash",
            "nombre": None,
            "documento": None,
            "telefono": None,
            "fecha_nacimiento": None,
            "direccion": None,
            "pais": None,
            "ciudad": None,
            "departamento": None,
        }
        with (
            patch("app.services.users.UserRepository") as user_repository,
            patch("app.services.users.RoleRepository") as role_repository,
        ):
            user_repository.return_value.get_for_login.return_value = record
            role_repository.return_value.get_user_access.return_value = access
            create_access_token.return_value = ("access", expires_at)
            create_refresh_token.return_value = ("refresh", expires_at)

            result = UserService(self.connection).login(
                UserLogin(
                    nombre_usuario="ana_27",
                    password="contrasena-segura",
                )
            )

        self.assertEqual(result["role"], "staff")
        self.assertEqual(
            result["permissions"],
            ["ACTUALIZAR_ESTADO", "VER_PEDIDOS"],
        )
        self.assertEqual(result["access_token"], "access")
        verify_password.assert_called_once_with("contrasena-segura", "stored-hash")
        user_repository.return_value.insert_refresh_token.assert_called_once()
        self.connection.commit.assert_called_once_with()


class OrderServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.connection = Mock()

    @patch("app.services.orders.PizzaRepository")
    @patch("app.services.orders.OrderRepository")
    def test_order_creation_calculates_totals_and_persists_details(
        self,
        order_repository: Mock,
        pizza_repository: Mock,
    ) -> None:
        pizza_repository.return_value.get_sale_price.return_value = Decimal("10.00")
        order_repository.return_value.create_order.return_value = 9

        result = OrderService(self.connection).create(
            27,
            PedidoCreate(items=[PedidoItem(idPizza=3, cantidad=2)]),
        )

        self.assertEqual(result["subtotal"], 20.0)
        self.assertEqual(result["impuesto"], 3.8)
        self.assertEqual(result["total"], 23.8)
        order_repository.return_value.create_order_detail.assert_called_once_with(
            9,
            3,
            2,
            Decimal("10.00"),
            Decimal("20.00"),
        )
        self.connection.commit.assert_called_once_with()

    @patch("app.services.orders.PizzaRepository")
    @patch("app.services.orders.OrderRepository")
    def test_customer_cannot_read_another_customers_order(
        self,
        order_repository: Mock,
        pizza_repository: Mock,
    ) -> None:
        order_repository.return_value.get_order.return_value = {
            "idPedido": 9,
            "idUsuario": 28,
            "estado": "pendiente",
            "subtotal": Decimal("10.00"),
            "impuesto": Decimal("1.90"),
            "descuento": Decimal("0.00"),
            "total": Decimal("11.90"),
        }

        with self.assertRaises(ForbiddenError):
            OrderService(self.connection).get_for_user(
                9,
                role="customer",
                user_id=27,
            )

        self.connection.commit.assert_not_called()

    @patch("app.services.orders.PizzaRepository")
    @patch("app.services.orders.OrderRepository")
    def test_invalid_order_transition_is_rejected_without_writing(
        self,
        order_repository: Mock,
        pizza_repository: Mock,
    ) -> None:
        order_repository.return_value.get_order_state.return_value = "pendiente"

        with self.assertRaises(ConflictError):
            OrderService(self.connection).update_state(
                9,
                role="delivery",
                new_state="entregado",
            )

        order_repository.return_value.update_order_state.assert_not_called()
        self.connection.commit.assert_not_called()


class ResourceServiceTests(unittest.TestCase):
    def test_create_commits_after_repository_write_and_read(self) -> None:
        connection = Mock()
        record = {"idPrecio": 5, "estado": True}
        with patch("app.services.resources.BaseRepository") as repository:
            repository.return_value.create.return_value = 5
            repository.return_value.get_by_id.return_value = record

            result = ResourceService(
                connection,
                Resource("Precio", "idPrecio", ("estado",)),
            ).create({"estado": True})

        self.assertEqual(result, record)
        repository.return_value.create.assert_called_once_with({"estado": True})
        connection.commit.assert_called_once_with()


class PastaBaseServiceTests(unittest.TestCase):
    def test_create_resolves_product_price_and_persists_calculated_item(self) -> None:
        connection = Mock()
        persisted = {
            "idPastaBase": 7,
            "estado": True,
            "list_items": [
                {
                    "idPrecio": 11,
                    "producto": "tomate",
                    "cantidad": 100,
                    "total": 250.0,
                },
                {
                    "idPrecio": 12,
                    "producto": "ajo",
                    "cantidad": 50,
                    "total": 75.0,
                },
            ],
        }
        payload = PastaBaseCreate(
            estado=True,
            list_items=[
                {"producto": "tomate", "cantidad": 100},
                {"producto": "ajo", "cantidad": 50},
            ],
        )
        with (
            patch("app.services.pasta_base.PastaBaseRepository") as prices_repository,
            patch("app.services.pasta_base.BaseRepository") as resource_repository,
        ):
            prices_repository.return_value.get_product_prices.return_value = {
                "tomate": [
                    ProductPrice(
                        product_id=1,
                        price_id=11,
                        price_per_gram=Decimal("2.5"),
                    )
                ],
                "ajo": [
                    ProductPrice(
                        product_id=2,
                        price_id=12,
                        price_per_gram=Decimal("1.5"),
                    )
                ],
            }
            resource_repository.return_value.create.return_value = 7
            resource_repository.return_value.get_by_id.return_value = persisted

            result = PastaBaseService(connection).create(payload)

        self.assertEqual(result["idPastaBase"], 7)
        self.assertEqual(result["list_items"][0]["total"], 250.0)
        self.assertEqual(result["cantidad_total"], 150)
        self.assertEqual(result["total"], 325.0)
        connection.commit.assert_called_once_with()
        create_values = resource_repository.return_value.create.call_args.args[0]
        self.assertTrue(create_values["estado"])
        self.assertEqual(
            create_values["list_items"].obj,
            [
                {
                    "idPrecio": 11,
                    "producto": "tomate",
                    "cantidad": 100,
                    "total": 250.0,
                },
                {
                    "idPrecio": 12,
                    "producto": "ajo",
                    "cantidad": 50,
                    "total": 75.0,
                },
            ],
        )

    def test_update_recalculates_items_when_the_list_changes(self) -> None:
        connection = Mock()
        existing = {
            "idPastaBase": 7,
            "estado": True,
            "list_items": [
                {
                    "idPrecio": 11,
                    "producto": "tomate",
                    "cantidad": 100,
                    "total": 250.0,
                }
            ],
        }
        payload = PastaBaseUpdate(
            list_items=[{"producto": "tomate", "cantidad": 150}],
        )
        with (
            patch("app.services.pasta_base.PastaBaseRepository") as prices_repository,
            patch("app.services.pasta_base.BaseRepository") as resource_repository,
        ):
            prices_repository.return_value.get_product_prices.return_value = {
                "tomate": [
                    ProductPrice(
                        product_id=1,
                        price_id=11,
                        price_per_gram=Decimal("2.5"),
                    )
                ]
            }
            resource_repository.return_value.get_by_id.side_effect = [
                existing,
                {
                    **existing,
                    "list_items": [
                        {
                            "idPrecio": 11,
                            "producto": "tomate",
                            "cantidad": 150,
                            "total": 375.0,
                        }
                    ],
                },
            ]
            resource_repository.return_value.update.return_value = True

            result = PastaBaseService(connection).update(7, payload)

        self.assertEqual(result["list_items"][0]["cantidad"], 150)
        self.assertEqual(result["list_items"][0]["total"], 375.0)
        persisted = resource_repository.return_value.update.call_args.args[1]
        self.assertEqual(
            persisted["list_items"].obj[0]["total"],
            375.0,
        )
        connection.commit.assert_called_once_with()

    def test_create_rejects_products_without_an_active_price(self) -> None:
        connection = Mock()
        payload = PastaBaseCreate(
            list_items=[{"producto": "tomate", "cantidad": 100}],
        )
        with (
            patch("app.services.pasta_base.PastaBaseRepository") as prices_repository,
            patch("app.services.pasta_base.BaseRepository") as resource_repository,
        ):
            prices_repository.return_value.get_product_prices.return_value = {
                "tomate": [
                    ProductPrice(
                        product_id=1,
                        price_id=None,
                        price_per_gram=None,
                    )
                ]
            }

            with self.assertRaisesRegex(NotFoundError, "no active price"):
                PastaBaseService(connection).create(payload)

        resource_repository.return_value.create.assert_not_called()
        connection.commit.assert_not_called()


class PasswordRecoveryServiceTests(unittest.TestCase):
    def test_reset_updates_credentials_and_revokes_tokens_in_one_commit(self) -> None:
        connection = Mock()
        with (
            patch(
                "app.services.password_recovery.PasswordRecoveryRepository"
            ) as recovery_repository,
            patch("app.services.password_recovery.UserRepository") as user_repository,
            patch(
                "app.services.password_recovery.hash_password",
                return_value="new-hash",
            ),
        ):
            recovery_repository.return_value.get_valid_token.return_value = (41, 27)
            user_repository.return_value.update_password.return_value = True

            result = PasswordRecoveryService(connection).reset(
                "reset-token",
                "nueva-contrasena-segura",
            )

        self.assertEqual(
            result,
            {"message": "Contraseña restablecida correctamente"},
        )
        user_repository.return_value.update_password.assert_called_once_with(
            27, "new-hash"
        )
        recovery_repository.return_value.mark_token_used.assert_called_once_with(41)
        recovery_repository.return_value.mark_all_unused_tokens_used.assert_called_once_with(
            27
        )
        user_repository.return_value.revoke_all_refresh_tokens.assert_called_once_with(
            27
        )
        connection.commit.assert_called_once_with()

    def test_reset_rejects_unknown_token_without_writes(self) -> None:
        connection = Mock()
        with patch(
            "app.services.password_recovery.PasswordRecoveryRepository"
        ) as recovery_repository:
            recovery_repository.return_value.get_valid_token.return_value = None

            with self.assertRaises(BadRequestError):
                PasswordRecoveryService(connection).reset(
                    "invalid-token",
                    "nueva-contrasena-segura",
                )

        connection.commit.assert_not_called()
