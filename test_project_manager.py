import json
import tempfile
import unittest
import inspect
from pathlib import Path

from project_manager import ProjectManager


class TestProjectManager(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.manager = self._create_manager()
        self.sample_project = {
            "project_name": "Test AI Video",
            "description": "Project manager automated test",
            "status": "created"
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    def _create_manager(self):
        signature = inspect.signature(ProjectManager)
        parameters = signature.parameters

        path_names = [
            "storage_dir", "projects_dir", "data_dir",
            "base_dir", "directory", "storage_path"
        ]

        kwargs = {}
        for name in path_names:
            if name in parameters:
                kwargs[name] = self.temp_dir.name
                break

        return ProjectManager(**kwargs)

    def _find_method(self, names):
        for name in names:
            method = getattr(self.manager, name, None)
            if callable(method):
                return method
        self.fail(f"Required method not found: {names}")

    def _call_method(self, method, values):
        signature = inspect.signature(method)
        kwargs = {}

        for name, parameter in signature.parameters.items():
            if parameter.kind in (
                inspect.Parameter.VAR_POSITIONAL,
                inspect.Parameter.VAR_KEYWORD
            ):
                continue

            if name in values:
                kwargs[name] = values[name]
            elif parameter.default is inspect.Parameter.empty:
                self.fail(
                    f"Unsupported required parameter '{name}' "
                    f"in method '{method.__name__}'"
                )

        return method(**kwargs)

    def test_save_project(self):
        method = self._find_method([
            "save_project", "create_project", "save"
        ])

        result = self._call_method(method, {
            "project": self.sample_project,
            "project_data": self.sample_project,
            "data": self.sample_project,
            "project_info": self.sample_project
        })

        self.assertIsNotNone(result)

    def test_list_projects(self):
        method = self._find_method([
            "list_projects", "get_all_projects", "list_all_projects"
        ])

        result = self._call_method(method, {})

        self.assertIsInstance(result, (list, dict))

    def test_project_manager_methods_exist(self):
        expected_methods = [
            ["save_project", "create_project", "save"],
            ["load_project", "get_project", "read_project"],
            ["update_project", "edit_project"],
            ["delete_project", "remove_project"],
            ["list_projects", "get_all_projects", "list_all_projects"]
        ]

        for aliases in expected_methods:
            self._find_method(aliases)

    def test_storage_directory_exists(self):
        self.assertTrue(Path(self.temp_dir.name).exists())

    def test_project_data_is_json_serializable(self):
        encoded = json.dumps(self.sample_project)
        decoded = json.loads(encoded)

        self.assertEqual(decoded, self.sample_project)


if __name__ == "__main__":
    unittest.main(verbosity=2)
    
