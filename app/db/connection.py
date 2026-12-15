import os
from pathlib import Path

import pyodbc
from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def _odbc_value(value: str) -> str:
    return "{" + value.replace("}", "}}") + "}"


def get_connection() -> pyodbc.Connection:
    required_variables = (
        "SQLSERVER_SERVER",
        "SQLSERVER_USERNAME",
        "SQLSERVER_PASSWORD",
    )
    missing_variables = [
        name for name in required_variables if not os.environ.get(name)
    ]
    if missing_variables:
        raise ValueError(
            "Missing required environment variables: "
            + ", ".join(missing_variables)
        )

    driver = os.environ.get("SQLSERVER_DRIVER", "ODBC Driver 18 for SQL Server")
    encryption = os.environ.get("SQLSERVER_ENCRYPT", "yes").strip().lower()
    trust_certificate = (
        os.environ.get("SQLSERVER_TRUST_SERVER_CERTIFICATE", "no")
        .strip()
        .lower()
    )
    if encryption not in {"yes", "no", "mandatory", "optional", "strict"}:
        raise ValueError("SQLSERVER_ENCRYPT has an unsupported value")
    if trust_certificate not in {"yes", "no"}:
        raise ValueError("SQLSERVER_TRUST_SERVER_CERTIFICATE must be yes or no")

    connection_parts = [
        f"DRIVER={_odbc_value(driver)}",
        f"SERVER={_odbc_value(os.environ['SQLSERVER_SERVER'])}",
    ]
    database = os.environ.get("SQLSERVER_DATABASE", "").strip()
    if database:
        connection_parts.append(f"DATABASE={_odbc_value(database)}")
    connection_parts.extend(
        (
            f"UID={_odbc_value(os.environ['SQLSERVER_USERNAME'])}",
            f"PWD={_odbc_value(os.environ['SQLSERVER_PASSWORD'])}",
            "Authentication=SqlPassword",
            f"Encrypt={encryption}",
            f"TrustServerCertificate={trust_certificate}",
        )
    )
    return pyodbc.connect(";".join(connection_parts), timeout=30)
