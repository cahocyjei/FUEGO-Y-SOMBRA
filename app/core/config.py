import os


API_TITLE = "Fuego y Sombra API"
API_VERSION = "1.0.0"
API_V1_PREFIX = os.environ.get("API_V1_PREFIX", "/api/v1").rstrip("/")

# Initial credentials for the only built-in SUPER-ADMIN account.
# Override this value in the environment before running app.db.init.
SUPER_ADMIN_USERNAME = os.environ.get("SUPER_ADMIN_USERNAME", "FStroyka")
SUPER_ADMIN_INITIAL_PASSWORD = os.environ.get(
    "SUPER_ADMIN_INITIAL_PASSWORD",
    "FStroyka!2026#A7",
)
