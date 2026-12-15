import os


API_TITLE = "Fuego y Sombra API"
API_VERSION = "1.0.0"
API_V1_PREFIX = os.environ.get("API_V1_PREFIX", "/api/v1").rstrip("/")
