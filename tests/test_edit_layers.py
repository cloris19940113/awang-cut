"""Unit tests for deleting a packaging layer from a project JSON."""

import json
import tempfile
import unittest
from pathlib import Path

from scripts.edit_layers import edit_project


class EditProjectTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.original = self.root / "project.json"
        self.output = self.root / "edited.json"
        self.project = {
            "source": "video.mp4",
            "font": "font.ttf",
            "layers": {
                "title": "title.png",
                "steps": "steps.json",
                "captions": ["one", "two"],
            },
            "metadata": {"name": "sample", "version": 3},
        }
        self.original.write_text(
            json.dumps(self.project, ensure_ascii=False), encoding="utf-8"
        )

    def test_deletes_title_and_preserves_other_content(self):
        edit_project(self.original, "删除标题图层，其他不动", self.output)

        result = json.loads(self.output.read_text(encoding="utf-8"))
        expected = json.loads(json.dumps(self.project))
        del expected["layers"]["title"]
        self.assertEqual(result, expected)

    def test_rejects_ambiguous_instruction_without_creating_output(self):
        with self.assertRaises(ValueError):
            edit_project(self.original, "标题和步骤都处理一下", self.output)

        self.assertFalse(self.output.exists())

    def test_refuses_to_overwrite_existing_output(self):
        existing = '{"keep":"existing"}\n'
        self.output.write_text(existing, encoding="utf-8")

        with self.assertRaises(FileExistsError):
            edit_project(self.original, "删除标题", self.output)

        self.assertEqual(self.output.read_text(encoding="utf-8"), existing)


if __name__ == "__main__":
    unittest.main()
