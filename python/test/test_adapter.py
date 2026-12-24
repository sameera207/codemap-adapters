import json
import os
import subprocess
import sys
import tempfile
import unittest

ADAPTER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bin", "codemap-adapter-python")


class AdapterTest(unittest.TestCase):
    """What the sample project in fixtures/shop can't show: messages, git, and the project's own Python."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name

    def write(self, file, text="", mode=0o644):
        path = os.path.join(self.root, file)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(path, mode)

    def edges(self, *args):
        env = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "CODEMAP_PYTHON_CHOSEN")}
        run = subprocess.run([sys.executable, ADAPTER, "edges", "--root", self.root, *args], env=env, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        return [(e["from"], e.get("to") or e["package"]) for e in json.loads(run.stdout)], run.stderr

    def test_a_file_that_does_not_parse_is_named_and_the_rest_still_checked(self):
        self.write("a.py", "import b\n")
        self.write("b.py", "def (\n")
        self.write("c.py", "import b\0\n")
        edges, err = self.edges()
        self.assertEqual(edges, [("a.py", "b.py")])
        self.assertIn("skipped: b.py: ", err)
        self.assertIn("skipped: c.py: ", err)

    def test_an_import_that_could_be_two_files_is_reported_not_guessed(self):
        for service in ("a", "b"):
            self.write(f"services/{service}/pyproject.toml")
            self.write(f"services/{service}/app/__init__.py")
        self.write("scripts/run.py", "import app\n")
        edges, err = self.edges()
        self.assertEqual(edges, [])
        self.assertIn("ambiguous: scripts/run.py:1 app could be services/a/app/__init__.py or services/b/app/__init__.py", err)

    def test_a_relative_import_with_no_file_is_reported(self):
        self.write("a.py", "from .gone import x\nfrom .... import y\n")
        edges, err = self.edges()
        self.assertEqual(edges, [])
        self.assertIn("unresolved: a.py:1 .gone.x", err)
        self.assertIn("unresolved: a.py:2 ....y", err)

    def test_ignored_files_are_left_out_unless_asked_for(self):
        self.write(".gitignore", "gen/\n")
        self.write("gen/a.py", "import b\n")
        self.write("b.py", "import os\n")
        subprocess.run(["git", "init", "-q", self.root], check=True)
        self.assertEqual(self.edges()[0], [("b.py", "os")])
        self.assertEqual(self.edges("--files", "gen/a.py")[0], [("gen/a.py", "b.py")])

    def test_virtual_environments_are_left_out_without_git(self):
        self.write("venv/lib/site-packages/lib.py", "import os\n")
        self.write("a.py", "import lib\n")
        self.assertEqual(self.edges()[0], [("a.py", "lib")])

    def test_uses_the_projects_python_when_it_is_newer(self):
        self.write("a.py", "import os\n")
        self.write(".venv/bin/python", "#!/bin/sh\necho '[]'\necho newer >&2\n", 0o755)
        self.write(".venv/pyvenv.cfg", "home = /x\nversion = 3.5.1\n")
        self.assertEqual(self.edges(), ([("a.py", "os")], ""))
        self.write(".venv/pyvenv.cfg", "home = /x\nversion_info = 3.99.1\n")
        self.assertEqual(self.edges(), ([], "newer\n"))


if __name__ == "__main__":
    unittest.main()
