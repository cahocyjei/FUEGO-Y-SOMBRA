from app.db.connection import get_connection
from app.db.schema import initialize_schema


def main() -> None:
    connection = get_connection()
    try:
        initialize_schema(connection)
    finally:
        connection.close()


if __name__ == "__main__":
    main()
