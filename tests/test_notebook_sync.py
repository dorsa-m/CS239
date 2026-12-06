"""The standalone notebook must contain the current package code."""

import importlib.util
import json
import unittest

from tests import _paths


class NotebookSyncTests(unittest.TestCase):
    def test_notebook_matches_package_sources(self):
        spec = importlib.util.spec_from_file_location("build_notebook", _paths.ROOT / "tools" / "build_notebook.py")
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        current = json.loads(builder.NOTEBOOK.read_text(encoding="utf-8"))
        self.assertEqual(
            builder.code_signature(current),
            builder.code_signature(builder.build()),
            "Notebook is out of date: run python tools/build_notebook.py",
        )


if __name__ == "__main__":
    unittest.main()
