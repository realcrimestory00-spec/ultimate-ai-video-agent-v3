
import tempfile
import unittest
import uuid
from pathlib import Path

from project_manager import ProjectManager


class TestProjectManager(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.projects_dir = Path(self.temp_dir.name)
        self.manager = ProjectManager(self.projects_dir)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_project(self):
        project = self.manager.create_project(
            name="Test Video",
            description="Project test",
            topic="AI technology",
            settings={"aspect_ratio": "9:16"},
        )

        self.assertTrue(uuid.UUID(project["project_id"]))
        self.assertEqual(project["name"], "Test Video")
        self.assertEqual(project["topic"], "AI technology")
        self.assertEqual(project["status"], "created")
        self.assertEqual(project["progress"], 0)
        self.assertIn("created_at", project)
        self.assertIn("updated_at", project)

    def test_save_and_load_project(self):
        project = self.manager.save_project(
            data={"name": "Saved Project", "status": "created"}
        )

        loaded = self.manager.load_project(project["project_id"])
        self.assertEqual(loaded["name"], "Saved Project")
        self.assertEqual(loaded["project_id"], project["project_id"])

    def test_update_project(self):
        project = self.manager.create_project(name="Before")

        updated = self.manager.update_project(
            project["project_id"],
            {"name": "After", "progress": 50},
        )

        self.assertEqual(updated["name"], "After")
        self.assertEqual(updated["progress"], 50)
        self.assertEqual(updated["created_at"], project["created_at"])
        self.assertGreaterEqual(
            updated["updated_at"],
            project["updated_at"],
        )

    def test_list_projects(self):
        self.manager.create_project(name="Project A")
        self.manager.create_project(name="Project B")

        projects = self.manager.list_projects()
        names = {project["name"] for project in projects}

        self.assertEqual(len(projects), 2)
        self.assertEqual(names, {"Project A", "Project B"})

    def test_delete_project(self):
        project = self.manager.create_project(name="Delete Me")

        result = self.manager.delete_project(project["project_id"])

        self.assertTrue(result)
        with self.assertRaises(FileNotFoundError):
            self.manager.load_project(project["project_id"])

    def test_invalid_project_id(self):
        with self.assertRaises(ValueError):
            self.manager.load_project("not-a-valid-uuid")

    def test_missing_project(self):
        missing_id = str(uuid.uuid4())

        with self.assertRaises(FileNotFoundError):
            self.manager.load_project(missing_id)

    def test_empty_project_name(self):
        with self.assertRaises(ValueError):
            self.manager.create_project(name="   ")

    def test_save_existing_project(self):
        project = self.manager.create_project(name="Original")
        updated = self.manager.save_project(
            project["project_id"],
            {"name": "Revised"},
        )

        self.assertEqual(updated["name"], "Revised")
        self.assertEqual(
            self.manager.load_project(project["project_id"])["name"],
            "Revised",
        )


if __name__ == "__main__":
    unittest.main()
    
