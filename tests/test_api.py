import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.db.dependencies import get_db
from app.db.dependencies import AuthenticatedUser, authenticate
from app.main import app


class ApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        app.dependency_overrides[authenticate] = lambda: AuthenticatedUser(
            idUsuario=1,
            nombre_usuario="FStroyka",
            role="admin",
            permissions=("REGISTRO", "LOGIN", "LEER", "CREAR", "ACTUALIZAR", "ELIMINAR"),
        )

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    def test_health_endpoint(self) -> None:
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_openapi_exposes_resource_schemas_and_business_routes(self) -> None:
        response = self.client.get("/openapi.json")
        specification = response.json()

        self.assertEqual(response.status_code, 200)
        self.assertIn("/api/v1/productos/", specification["paths"])
        self.assertIn(
            "ProductoCreate",
            specification["components"]["schemas"],
        )
        self.assertIn("/api/v1/pizzas/calcular", specification["paths"])
        self.assertIn(
            "/api/v1/costos-pizza/{cost_id}/ingredientes",
            specification["paths"],
        )

    def test_pizza_calculation_route_precedes_integer_resource_route(self) -> None:
        app.dependency_overrides[get_db] = lambda: None
        try:
            response = self.client.post("/api/v1/pizzas/calcular")
        finally:
            app.dependency_overrides.clear()

        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"][0]["loc"][0], "body")

    def test_create_product_uses_validated_schema_and_returns_created_record(self) -> None:
        record = {
            "idProducto": 12,
            "nombre": "Queso",
            "marca": "Fresco",
            "empaque": "Bolsa",
            "unixEmpaque": 1,
            "pesoGr": 500,
        }
        app.dependency_overrides[get_db] = lambda: object()
        try:
            with patch("app.api.v1.endpoints.crud.ResourceService") as service:
                service.return_value.create.return_value = record
                response = self.client.post(
                    "/api/v1/productos/",
                    json={
                        key: value
                        for key, value in record.items()
                        if key != "idProducto"
                    },
                )
        finally:
            app.dependency_overrides.clear()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json(), record)

    def test_create_tamano_returns_postgres_column_names_in_api_casing(self) -> None:
        record = {"idTamano": 1, "tamano": "personal", "porciones": 4}
        app.dependency_overrides[get_db] = lambda: object()
        try:
            with patch("app.api.v1.endpoints.crud.ResourceService") as service:
                service.return_value.create.return_value = record
                response = self.client.post(
                    "/api/v1/tamanos/",
                    json={"tamano": "personal", "porciones": 4},
                )
        finally:
            app.dependency_overrides.clear()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json(),
            {"idTamano": 1, "tamano": "personal", "porciones": 4},
        )
