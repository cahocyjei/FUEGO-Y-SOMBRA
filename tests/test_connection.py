import os
import unittest
from unittest.mock import Mock, patch

from app.db.connection import get_connection


class ConnectionTests(unittest.TestCase):
    def test_connection_requires_non_empty_database_url(self) -> None:
        with patch.dict(os.environ, {"DATABASE_URL": "  "}):
            with self.assertRaisesRegex(ValueError, "DATABASE_URL"):
                get_connection()

    @patch("app.db.connection.psycopg.connect")
    def test_connection_uses_database_url_and_timeout(self, connect: Mock) -> None:
        with patch.dict(
            os.environ,
            {"DATABASE_URL": " postgresql://user:pass@example.test/db "},
        ):
            get_connection()

        connect.assert_called_once_with(
            "postgresql://user:pass@example.test/db",
            connect_timeout=30,
        )
