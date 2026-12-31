"""Build the local marketplace archive from an explicit list of public files."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = Path("plugins/lightx2v-studio")
SKILL = PLUGIN / "skills/studio-entry"
MARKET = Path(".agents/plugins/marketplace.json")
FILES = (
    MARKET, PLUGIN / "plugin.json", PLUGIN / "LICENSE", PLUGIN / "README.md",
    PLUGIN / "assets/lightx2v-32.png", PLUGIN / "assets/lightx2v-192.png",
    SKILL / "SKILL.md", SKILL / "lightx2v-use.md", SKILL / "agents/openai.yaml",
    *(SKILL / "scripts" / (name + ".py") for name in ("rules", "quote", "compare")),
    *(SKILL / "references" / (name + ".md") for name in (
        "creation", "cli", "compare-cli", "desktop", "generation", "product-shot", "s2v-multi", "voice-tts")),
)
FOLDER = "LightX2V-Studio-CLI"


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def contents():
    for path in FILES:
        src = ROOT / path
        check(src.is_file() and src.resolve() == src.absolute(), f"missing file or link: {path}")
        body = src.read_bytes()
        if src.suffix == ".md":
            for ref in re.findall(r"\]\(([^)]+)\)", body.decode("utf-8")):
                if ref.startswith(("https://", "#")):
                    continue
                local = (src.parent / ref.split("#")[0]).resolve()
                check(local.is_relative_to(ROOT) and local.relative_to(ROOT) in FILES, f"broken link: {path} {ref}")
        if path.suffix == ".py":
            compile(body, str(path), "exec")
        yield (FOLDER + "/" + path.as_posix()), body


def build(out):
    plugin = json.loads((ROOT / PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    market = json.loads((ROOT / MARKET).read_text(encoding="utf-8"))
    check(len(market["plugins"]) == 1 and market["plugins"][0]["name"] == plugin["name"] == PLUGIN.name,
          "exactly one CLI plugin expected")
    check(market["plugins"][0]["source"] == {"source": "local", "path": "./" + PLUGIN.as_posix()}, "source")
    ext = plugin["extensions"]["com.openai"]
    check(ext.get("requires_local_executor") is True and "mcpServers" not in plugin, "local execution")
    ui = ext["interface"]
    check(ui["displayName"] == "LightX2V Studio" and ui["shortDescription"] == "图片、视频、数字人与画布创作"
          and len(ui["defaultPrompt"]) == 3, "brand")
    for key, size in (("composerIcon", 32), ("logo", 192)):
        icon = PLUGIN / ui[key]
        check(icon in FILES, key)
        image = (ROOT / icon).read_bytes()
        check(image[:8] == b"\x89PNG\r\n\x1a\n" and image[16:24] == size.to_bytes(4, "big") * 2, key)
    check(list((ROOT / PLUGIN).rglob("SKILL.md")) == [ROOT / SKILL / "SKILL.md"], "duplicate skill")
    check(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[a-z0-9.]+)?", plugin["version"]), "version")
    public = dict(contents())
    out.mkdir(parents=True, exist_ok=True)
    dest = out / f"{FOLDER}-{plugin['version']}.zip"
    with ZipFile(dest, "x") as z:
        for name, body in sorted(public.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, body, ZIP_DEFLATED, compresslevel=9)
    with ZipFile(dest) as z:
        check(z.testzip() is None and z.namelist() == sorted(public), "archive index")
        check(all(z.read(k) == v for k, v in public.items()), "archive contents")
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path, help="directory without an existing archive of the same name")
    archive = build(parser.parse_args().output)
    print(hashlib.sha256(archive.read_bytes()).hexdigest(), archive.name)
