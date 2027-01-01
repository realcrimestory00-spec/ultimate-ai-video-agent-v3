import tempfile
import unittest
import uuid
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

import api
from project_manager import ProjectManager


class TestProjectAPI(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_manager = api.project_manager

        api.project_manager = ProjectManager(Path(self.temp_dir.name))

        app = FastAPI()
        app.include_router(api.router)
        self.client = TestClient(app)

    def tearDown(self):
        api.project_manager = self.original_manager
        self.temp_dir.cleanup()

    def test_create_project(self):
        response = self.client.post(
            "/api/projects",
            json={
                "name": "API Test Project",
                "description": "Created by API test",
                "topic": "Artificial Intelligence",
                "settings": {"aspect_ratio": "9:16"},
            },
        )

        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["name"], "API Test Project")
        self.assertIn("project_id", data)

    def test_list_projects(self):
        self.client.post(
            "/api/projects",
            json={"name": "Project One"},
        )

        response = self.client.get("/api/projects")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["projects"]), 1)

    def test_get_project(self):
        created = self.client.post(
            "/api/projects",
            json={"name": "Get Test"},
        ).json()

        response = self.client.get(
            f"/api/projects/{created['project_id']}"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["name"], "Get Test")

    def test_update_project(self):
        created = self.client.post(
            "/api/projects",
            json={"name": "Before Update"},
        ).json()

        response = self.client.patch(
            f"/api/projects/{created['project_id']}",
            json={"name": "After Update", "progress": 60},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["name"], "After Update")
        self.assertEqual(response.json()["progress"], 60)

    def test_delete_project(self):
        created = self.client.post(
            "/api/projects",
            json={"name": "Delete Test"},
        ).json()

        response = self.client.delete(
            f"/api/projects/{created['project_id']}"
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])

        get_response = self.client.get(
            f"/api/projects/{created['project_id']}"
        )
        self.assertEqual(get_response.status_code, 404)

    def test_invalid_project_id_returns_400(self):
        response = self.client.get("/api/projects/not-a-uuid")
        self.assertEqual(response.status_code, 400)

    def test_missing_project_returns_404(self):
        missing_id = str(uuid.uuid4())
        response = self.client.get(f"/api/projects/{missing_id}")
        self.assertEqual(response.status_code, 404)

    def test_empty_name_is_rejected(self):
        response = self.client.post(
            "/api/projects",
            json={"name": ""},
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
    
