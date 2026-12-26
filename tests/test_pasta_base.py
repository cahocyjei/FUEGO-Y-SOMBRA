import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.db.dependencies import AuthenticatedUser, authenticate, get_db
from app.main import app
from app.schemas.resources import PastaBaseCreate
from app.services.pasta_base import PastaBase


class PastaBaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.pasta_base = PastaBase(
            tomate=1,
            aceite=2,
            azucar=3,
            sal=4,
            oregano=5,
            ajo=6,
        )

    def test_pasta_base_defaults_to_active(self) -> None:
        self.assertTrue(self.pasta_base.estado)

    def test_pasta_base_schema_does_not_allow_inactive_state(self) -> None:
        with self.assertRaises(ValidationError):
            PastaBaseCreate(
                tomate=1,
                aceite=2,
                azucar=3,
                sal=4,
                oregano=5,
                ajo=6,
                estado=False,
                cantidad_tomate=1,
                cantidad_aceite=1,
                cantidad_azucar=1,
                cantidad_sal=1,
                cantidad_oregano=1,
                cantidad_ajo=1,
            )

    def test_calculates_total_weight_and_cost_from_ingredient_inputs(self) -> None:
        result = self.pasta_base.calcular_peso_y_precio(
            {
                1: 2.0,
                2: 3.0,
                3: 1.5,
                4: 0.5,
                5: 4.0,
                6: 5.0,
            },
            cantidad_tomate=100,
            cantidad_aceite=20,
            cantidad_azucar=10,
            cantidad_sal=5,
            cantidad_oregano=3,
            cantidad_ajo=2,
        )

        self.assertEqual(result, (140, 299.5))

    def test_requires_an_active_price_for_each_product(self) -> None:
        with self.assertRaisesRegex(LookupError, "no active price per gram"):
            self.pasta_base.calcular_peso_y_precio(
                {
                    1: 2.0,
                    2: None,
                    3: 1.5,
                    4: 0.5,
                    5: 4.0,
                    6: 5.0,
                },
                cantidad_tomate=100,
                cantidad_aceite=20,
                cantidad_azucar=10,
                cantidad_sal=5,
                cantidad_oregano=3,
                cantidad_ajo=2,
            )

    def test_rejects_negative_ingredient_quantities(self) -> None:
        with self.assertRaisesRegex(ValueError, "quantities cannot be negative"):
            self.pasta_base.calcular_peso_y_precio(
                {},
                cantidad_tomate=-1,
                cantidad_aceite=20,
                cantidad_azucar=10,
                cantidad_sal=5,
                cantidad_oregano=3,
                cantidad_ajo=2,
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

    def test_create_pasta_base_persists_product_references(self) -> None:
        record = {
            "idPastaBase": 7,
            "tomate": 1,
            "aceite": 2,
            "azucar": 3,
            "sal": 4,
            "oregano": 5,
            "ajo": 6,
            "estado": True,
            "cantidad_tomate": 100,
            "cantidad_aceite": 20,
            "cantidad_azucar": 10,
            "cantidad_sal": 5,
            "cantidad_oregano": 3,
            "cantidad_ajo": 2,
            "peso_total": 140,
            "precio_total": 299.5,
        }
        app.dependency_overrides[get_db] = lambda: object()
        try:
            with patch(
                "app.services.pasta_base.PastaBaseService.create",
                return_value=record,
            ) as create_service:
                payload = {
                    "tomate": 1,
                    "aceite": 2,
                    "azucar": 3,
                    "sal": 4,
                    "oregano": 5,
                    "ajo": 6,
                    "estado": True,
                    "cantidad_tomate": 100,
                    "cantidad_aceite": 20,
                    "cantidad_azucar": 10,
                    "cantidad_sal": 5,
                    "cantidad_oregano": 3,
                    "cantidad_ajo": 2,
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
            "tomate": 1,
            "aceite": 2,
            "azucar": 3,
            "sal": 4,
            "oregano": 5,
            "ajo": 6,
            "estado": True,
            "cantidad_tomate": 100,
            "cantidad_aceite": 20,
            "cantidad_azucar": 10,
            "cantidad_sal": 5,
            "cantidad_oregano": 3,
            "cantidad_ajo": 2,
            "peso_total": 140,
            "precio_total": 299.5,
        }
        app.dependency_overrides[get_db] = lambda: object()
        try:
            with patch(
                "app.services.pasta_base.PastaBaseService.update",
                return_value=record,
            ) as update_service:
                response = self.client.put(
                    "/api/v1/pasta-base/7",
                    json={
                        key: value
                        for key, value in record.items()
                        if key != "idPastaBase"
                        and key not in {
                            "peso_total",
                            "precio_total",
                        }
                    },
                )
        finally:
            app.dependency_overrides.clear()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), record)
