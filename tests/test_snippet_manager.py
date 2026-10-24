"""
Unit tests for Snippet Manager.
Tests CRUD operations, search, categorization, persistence, duplication, and JSON import/export.
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from app.snippet_manager import SnippetManager, Snippet


class TestSnippetManager(unittest.TestCase):

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.mgr = SnippetManager(data_dir=self.temp_dir)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_default_seed_snippets(self):
        snippets = self.mgr.get_all()
        self.assertGreaterEqual(len(snippets), 4)

    def test_add_snippet(self):
        snip = self.mgr.add(
            name="Test Snippet",
            content="Line 1\nLine 2",
            category="Testing",
            hotkey="Ctrl+Alt+T",
            typing_mode="fast"
        )
        self.assertEqual(snip.name, "Test Snippet")
        self.assertEqual(snip.category, "Testing")
        self.assertEqual(snip.typing_mode, "fast")

        # Verify retrieval
        found = self.mgr.get_by_id(snip.id)
        self.assertIsNotNone(found)
        self.assertEqual(found.content, "Line 1\nLine 2")

    def test_update_snippet(self):
        snip = self.mgr.add(name="Old Name", content="Old Content")
        updated = self.mgr.update(snip.id, name="New Name", content="New Content")
        self.assertIsNotNone(updated)
        self.assertEqual(updated.name, "New Name")
        self.assertEqual(updated.content, "New Content")

    def test_delete_snippet(self):
        snip = self.mgr.add(name="To Delete", content="bye")
        self.assertTrue(self.mgr.delete(snip.id))
        self.assertIsNone(self.mgr.get_by_id(snip.id))

    def test_duplicate_snippet(self):
        snip = self.mgr.add(name="Template", content="Hello World", category="Email")
        dup = self.mgr.duplicate(snip.id)
        self.assertIsNotNone(dup)
        self.assertNotEqual(dup.id, snip.id)
        self.assertIn("Copy", dup.name)
        self.assertEqual(dup.content, "Hello World")
        self.assertEqual(dup.hotkey, "")  # Cleared to prevent collision

    def test_search_snippets(self):
        self.mgr.add(name="Greeting Morning", content="Good morning team", category="Work")
        self.mgr.add(name="Farewell Evening", content="Have a great evening", category="Work")
        self.mgr.add(name="Git Commit Template", content="feat: commit message", category="Code")

        results = self.mgr.search(query="Morning")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].name, "Greeting Morning")

        code_results = self.mgr.search(category="Code")
        self.assertTrue(any("Git Commit" in s.name for s in code_results))

    def test_json_export_and_import(self):
        export_file = self.temp_dir / "exported_snippets.json"
        self.assertTrue(self.mgr.export_json(export_file))
        self.assertTrue(export_file.exists())

        # Create new manager in clean directory
        new_temp = Path(tempfile.mkdtemp())
        try:
            new_mgr = SnippetManager(data_dir=new_temp)
            imported_count = new_mgr.import_json(export_file, merge=False)
            self.assertGreater(imported_count, 0)
            self.assertEqual(len(new_mgr.get_all()), imported_count)
        finally:
            shutil.rmtree(new_temp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
