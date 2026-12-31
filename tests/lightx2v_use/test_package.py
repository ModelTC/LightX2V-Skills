"""No CLI, network, credentials or Codex configuration required."""
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from build_plugin import FILES, FOLDER, PLUGIN, ROOT, SKILL, build


class TestDistribution(unittest.TestCase):
    def test_single_skill_and_starters(self):
        entry = (ROOT / SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("\nname: studio-entry\n", entry)
        self.assertIn("](lightx2v-use.md)", entry)
        self.assertNotIn("scripts/", entry)
        skill = (ROOT / SKILL / "lightx2v-use.md").read_text(encoding="utf-8")
        self.assertIn("\nname: lightx2v-use\n", skill)
        self.assertIn("references/compare-cli.md", skill)
        self.assertIn("references/desktop.md", skill)
        self.assertTrue((ROOT / ".agents/skills/lightx2v-ai-video-generation/SKILL.md").is_file())
        plugin = json.loads((ROOT / PLUGIN / "plugin.json").read_text(encoding="utf-8"))
        ui = plugin["extensions"]["com.openai"]["interface"]
        readme = (ROOT / PLUGIN / "README.md").read_text(encoding="utf-8")
        for text in ui["defaultPrompt"]:
            self.assertIn(text, readme)

    def test_transport_independent_creative_guide(self):
        body = (ROOT / SKILL / "references/creation.md").read_text(encoding="utf-8")
        for token in ("studio_prepare", "studio_quote", "lightx2v ", "oauth", "mcp.json", ".py", "canvas run", "--"):
            self.assertNotIn(token, body.lower())

    def test_reproducible_zip_and_exact_allowlist(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first, second = build(root / "one"), build(root / "two")
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with ZipFile(first) as z:
                self.assertEqual(sorted(z.namelist()), sorted(f"{FOLDER}/{p}" for p in FILES))
                self.assertFalse(any(w in p for p in z.namelist() for w in
                                     ("__pycache__", "mcp.json", ".lightx2v/", "tests/", "ticket.json")))
                self.assertEqual(sum(p.endswith("/SKILL.md") for p in z.namelist()), 1)
                for p in z.namelist():
                    if p.endswith((".py", ".md", ".yaml", ".json")):
                        text = z.read(p).decode("utf-8")
                        self.assertNotIn("/Users/", text)
                        self.assertNotIn("127.0.0.1:8088", text)
                        self.assertNotIn("use-qa-canvas", text)
            with self.assertRaises(FileExistsError):
                build(root / "one")
