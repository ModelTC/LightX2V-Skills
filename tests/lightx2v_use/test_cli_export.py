"""The CLI advertises one creation Skill. The Studio plugin only routes to it or a fallback."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from export_cli import CANVAS, ROOT, SKILL, USE, export, snapshot, verify


class TestExport(unittest.TestCase):
    def test_one_creation_entry_and_a_distinct_studio_entry(self):
        files = snapshot()
        self.assertIn(b"allow_implicit_invocation: true", files[USE / "agents/openai.yaml"])
        self.assertEqual(SKILL.name, "studio-entry")
        self.assertNotIn(USE / "lightx2v-use.md", files)
        self.assertEqual(files[USE / "SKILL.md"], (ROOT / SKILL / "lightx2v-use.md").read_bytes())
        self.assertNotEqual(files[USE / "SKILL.md"], (ROOT / SKILL / "SKILL.md").read_bytes())

    def test_shared_scripts_and_references(self):
        files = snapshot()
        actual = {p.relative_to(USE) for p in files if p.is_relative_to(USE)}
        expected = {p.relative_to(ROOT / SKILL) for p in (ROOT / SKILL).rglob("*")
                    if p.is_file() and p.suffix in (".py", ".yaml", ".md") and p.name != "lightx2v-use.md"}
        self.assertEqual(actual, expected)
        for p in actual - {Path("SKILL.md"), Path("agents/openai.yaml")}:
            self.assertEqual(files[USE / p], (ROOT / SKILL / p).read_bytes())
        self.assertNotIn(b"allow_implicit_invocation: false", (ROOT / SKILL / "agents/openai.yaml").read_bytes())
        self.assertEqual({p.name for p in files if p.parent == CANVAS / "references"},
                         {"generation.md", "voice-tts.md", "s2v-multi.md"})
        for p in files:
            if p.parent == CANVAS / "references":
                self.assertEqual(files[p], files[USE / "references" / p.name])
        self.assertNotIn(b"../", files[CANVAS / "SKILL.md"])
        manifest = json.loads(files.pop(Path("bundle.json")))
        self.assertEqual(set(manifest["skills"]), {USE.name, CANVAS.name})
        self.assertEqual({Path(skill) / p: digest for skill, entries in manifest["skills"].items()
                          for p, digest in entries.items()},
                         {p: hashlib.sha256(data).hexdigest() for p, data in files.items()})

    def test_fresh_only_and_detect_drift(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "skills"
            export(root)
            verify(root)
            with self.assertRaises(FileExistsError):
                export(root)
            extra = root / USE / "local"
            extra.write_text("unknown")
            with self.assertRaisesRegex(ValueError, "local"):
                verify(root)
            extra.unlink()
            (root / CANVAS / "SKILL.md").write_text("changed")
            with self.assertRaisesRegex(ValueError, "SKILL.md"):
                verify(root)
