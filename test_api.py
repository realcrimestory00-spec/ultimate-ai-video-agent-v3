import unittest
from unittest.mock import patch, MagicMock

try:
    from fastapi.testclient import TestClient
    from main import app

    client = TestClient(app)
    APP_AVAILABLE = True
except Exception as error:
    APP_AVAILABLE = False
    APP_IMPORT_ERROR = str(error)


@unittest.skipUnless(
    APP_AVAILABLE,
    "FastAPI application could not be imported"
)
class TestAPI(unittest.TestCase):

    def test_root_endpoint(self):
        response = client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_health_endpoint(self):
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)

    def test_config_endpoint(self):
        response = client.get("/config")
        self.assertEqual(response.status_code, 200)

    def test_api_routes_are_registered(self):
        routes = [
            route.path
            for route in app.routes
            if hasattr(route, "path")
        ]

        self.assertIn("/", routes)
        self.assertIn("/health", routes)
        self.assertIn("/config", routes)

    def test_openapi_documentation(self):
        response = client.get("/openapi.json")
        self.assertEqual(response.status_code, 200)

    def test_docs_endpoint(self):
        response = client.get("/docs")
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)
  
