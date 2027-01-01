import unittest
from decimal import Decimal
from unittest.mock import patch

from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.db.dependencies import AuthenticatedUser, authenticate, get_db
from app.main import app
from app.schemas.pasta_base import PastaBaseCreate, PastaBaseItemCreate
from app.services.pasta_base import PastaBaseService


class PastaBaseTests(unittest.TestCase):
    def test_pasta_base_accepts_only_supported_products_and_quantity_bounds(
        self,
    ) -> None:
        payload = PastaBaseCreate(
            estado=False,
            list_items=[
                {"producto": "tomate", "cantidad": 5},
                {"producto": "oregano", "cantidad": 1000},
            ],
        )

        self.assertFalse(payload.estado)
        self.assertEqual(
            payload.list_items[0],
            PastaBaseItemCreate(producto="tomate", cantidad=5),
        )
        self.assertEqual(payload.list_items[1].cantidad, 1000)

    def test_pasta_base_rejects_unknown_products_and_out_of_range_quantities(
        self,
    ) -> None:
        with self.assertRaises(ValidationError):
            PastaBaseCreate(list_items=[])
        with self.assertRaises(ValidationError):
            PastaBaseCreate(
                list_items=[{"producto": "pimenton", "cantidad": 100}]
            )
        for quantity in (4, 1001):
            with self.subTest(quantity=quantity), self.assertRaises(ValidationError):
                PastaBaseCreate(
                    list_items=[{"producto": "tomate", "cantidad": quantity}]
            )

    def test_calculates_item_total_from_price_per_gram_and_quantity(self) -> None:
        self.assertEqual(
            PastaBaseService.calcular_total(Decimal("2.5"), 100),
            250.0,
        )


class PastaBaseApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        app.dependency_overrides[authenticate] = lambda: AuthenticatedUser(
            idUsuario=1,
            nombre_usuario="FStroyka",
            role="admin",
            permissions=("LEER", "CREAR", "ACTUALIZAR", "ELIMINAR"),
        )

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    def test_pasta_base_crud_routes_are_registered(self) -> None:
        specification = self.client.get("/openapi.json").json()

        self.assertIn("/api/v1/pasta-base/", specification["paths"])
        self.assertIn("/api/v1/pasta-base/{record_id}", specification["paths"])
        self.assertIn("PastaBaseCreate", specification["components"]["schemas"])
        operation = specification["paths"]["/api/v1/pasta-base/"]["post"]
        self.assertEqual(operation["security"], [{"HTTPBearer": []}])
        item_schema = specification["components"]["schemas"]["PastaBaseItemCreate"]
        self.assertEqual(
            item_schema["properties"]["producto"]["enum"],
            ["tomate", "cebolla", "ajo", "sal", "azucar", "oregano"],
        )
        self.assertEqual(item_schema["properties"]["cantidad"]["minimum"], 5)
        self.assertEqual(item_schema["properties"]["cantidad"]["maximum"], 1000)

    def test_create_pasta_base_persists_product_references(self) -> None:
        record = {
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
            "cantidad_total": 100,
            "total": 250.0,
        }
        app.dependency_overrides[get_db] = lambda: object()
        try:
            with patch(
                "app.services.pasta_base.PastaBaseService.create",
                return_value=record,
            ) as create_service:
                payload = {
                    "estado": True,
                    "list_items": [
                        {"producto": "tomate", "cantidad": 100}
                    ],
                }
                response = self.client.post(
                    "/api/v1/pasta-base/",
                    json=payload,
                )
        finally:
            app.dependency_overrides.clear()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json(), record)
        self.assertEqual(create_service.call_count, 1)

    def test_update_pasta_base_does_not_require_creation_quantities(self) -> None:
        record = {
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
        app.dependency_overrides[get_db] = lambda: object()
        try:
            with patch(
                "app.services.pasta_base.PastaBaseService.update",
                return_value=record,
            ):
                response = self.client.put(
                    "/api/v1/pasta-base/7",
                    json={
                        "list_items": [
                            {"producto": "tomate", "cantidad": 100}
                        ]
                    },
                )
        finally:
            app.dependency_overrides.clear()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), record)
