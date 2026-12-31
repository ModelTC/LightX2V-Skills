"""Export public CLI release files from the same allowlist as the Studio plugin."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_plugin import FOLDER, ROOT, SKILL, check, contents

CLI = ROOT / "distributions/cli"
USE = Path("lightx2v-use")
CANVAS = Path("lightx2v-canvas")


def source(name):
    path = CLI / name
    check(path.is_file() and path.resolve() == path, f"missing file or link: {path}")
    return path.read_bytes()


def snapshot():
    prefix = f"{FOLDER}/{SKILL.as_posix()}/"
    result = {USE / name[len(prefix):]: body for name, body in contents() if name.startswith(prefix)}
    # Both channels use the same creative guide. Only Codex's plugin needs a routing entry.
    result[USE / "SKILL.md"] = result.pop(USE / "lightx2v-use.md")
    result[USE / "agents/openai.yaml"] = source("lightx2v-use.openai.yaml")
    guide = source("lightx2v-canvas.md").decode("utf-8").replace(f"](../../{SKILL.as_posix()}/", "](")
    result[CANVAS / "SKILL.md"] = guide.encode("utf-8")
    for link in re.findall(r"\]\(([^)]+)\)", guide):
        if link.startswith(("https://", "#")):
            continue
        ref = Path(link.split("#")[0])
        check(ref.parent == Path("references") and USE / ref in result, f"broken canvas reference: {link}")
        result[CANVAS / ref] = result[USE / ref]
    manifest = {"source": "ModelTC/LightX2V-Skills", "skills": {
        name.name: {p.relative_to(name).as_posix(): hashlib.sha256(data).hexdigest()
                    for p, data in result.items() if p.is_relative_to(name)}
        for name in (CANVAS, USE)
    }}
    result[Path("bundle.json")] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    return result


def verify(root):
    expected = snapshot()
    check(root.is_dir() and not root.is_symlink(), "expected a real skills directory")
    actual = {}
    for path in root.rglob("*"):
        check(not path.is_symlink(), f"unexpected link: {path}")
        if path.is_file():
            actual[path.relative_to(root)] = path.read_bytes()
    changed = sorted(str(p) for p in actual.keys() | expected.keys() if actual.get(p) != expected.get(p))
    check(not changed, "CLI snapshot differs: " + ", ".join(changed))


def export(root):
    payload = snapshot()
    root.mkdir(parents=True, exist_ok=False)
    for path, content in payload.items():
        out = root / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(content)
    verify(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path, help="new directory, or the existing CLI skills root with --check")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    (verify if args.check else export)(args.directory)
    print("Verified lightx2v-canvas and lightx2v-use")
