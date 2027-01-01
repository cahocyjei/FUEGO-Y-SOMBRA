import unittest
from decimal import Decimal
from unittest.mock import patch

from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.db.dependencies import AuthenticatedUser, authenticate, get_db
from app.main import app
from app.schemas.masa_base import MasaBaseCreate, MasaBaseItemCreate
from app.services.masa_base import MasaBaseService


class MasaBaseTests(unittest.TestCase):
    def test_accepts_supported_products_and_quantity_bounds(self) -> None:
        payload = MasaBaseCreate(
            estado=False,
            list_items=[
                {"producto": "harina", "cantidad": 5},
                {"producto": "agua", "cantidad": 1000},
                {"producto": "azúcar", "cantidad": 100},
            ],
        )

        self.assertFalse(payload.estado)
        self.assertEqual(payload.list_items[0].cantidad, 5)
        self.assertEqual(payload.list_items[1].cantidad, 1000)
        self.assertEqual(payload.list_items[2].producto, "azucar")

    def test_rejects_unknown_products_and_out_of_range_quantities(self) -> None:
        with self.assertRaises(ValidationError):
            MasaBaseCreate(list_items=[{"producto": "tomate", "cantidad": 100}])
        for quantity in (4, 1001):
            with self.subTest(quantity=quantity), self.assertRaises(ValidationError):
                MasaBaseCreate(
                    list_items=[{"producto": "harina", "cantidad": quantity}]
                )

    def test_calculates_item_total(self) -> None:
        self.assertEqual(
            MasaBaseService.calcular_total(Decimal("2.5"), 100),
            250.0,
        )


class MasaBaseApiTests(unittest.TestCase):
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

    def test_masa_base_crud_routes_are_registered(self) -> None:
        specification = self.client.get("/openapi.json").json()

        self.assertIn("/api/v1/masa-base/", specification["paths"])
        self.assertIn("/api/v1/masa-base/{record_id}", specification["paths"])
        item_schema = specification["components"]["schemas"]["MasaBaseItemCreate"]
        self.assertIn("harina", item_schema["properties"]["producto"]["enum"])
        self.assertIn("agua", item_schema["properties"]["producto"]["enum"])
        self.assertEqual(item_schema["properties"]["cantidad"]["minimum"], 5)
        self.assertEqual(item_schema["properties"]["cantidad"]["maximum"], 1000)

    def test_create_masa_base_persists_calculated_items(self) -> None:
        record = {
            "idMasaBase": 3,
            "estado": True,
            "list_items": [
                {
                    "idPrecio": 11,
                    "precio_gramo": 2.5,
                    "producto": "harina",
                    "cantidad": 100,
                    "total": 250.0,
                },
                {
                    "idPrecio": None,
                    "precio_gramo": 0.0,
                    "producto": "agua",
                    "cantidad": 200,
                    "total": 0.0,
                },
            ],
            "cantidad_total": 300,
            "total": 250.0,
        }
        app.dependency_overrides[get_db] = lambda: object()
        try:
            with patch(
                "app.services.masa_base.MasaBaseService.create",
                return_value=record,
            ):
                response = self.client.post(
                    "/api/v1/masa-base/",
                    json={
                        "estado": True,
                        "list_items": [
                            {"producto": "harina", "cantidad": 100},
                            {"producto": "agua", "cantidad": 200},
                        ],
                    },
                )
        finally:
            app.dependency_overrides.clear()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json(), record)
