"""What people install: one version everywhere, no stray files, and the rules of the plugin directory."""

import ast
import json
import re
import subprocess
from pathlib import Path

from bps_core import ATTRIBUTION, __version__

ROOT = Path(__file__).parent.parent
PLUGIN = ROOT / "plugins" / "acuandata"
SKILL = PLUGIN / "skills" / "riset-bps"


def test_the_version_is_the_same_everywhere() -> None:
    manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["version"] == __version__
    assert f'version: "{__version__}"' in (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert f"## [{__version__}]" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")


def test_the_plugin_folder_holds_only_small_expected_files() -> None:
    listed = subprocess.run(["git", "ls-files", "."], cwd=PLUGIN, check=True, capture_output=True, text=True)
    files = [PLUGIN / name for name in listed.stdout.splitlines()]
    assert files
    assert {file.suffix for file in files} <= {".py", ".md", ".csv", ".json", ".toml", ".lock", ".png", ""}
    assert all(file.stat().st_size < 256 * 1024 for file in files)


def test_the_skill_follows_the_specification() -> None:
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    description = re.search(r"description: >-\n((?:  .+\n)+)", text)
    assert description
    assert len(" ".join(description.group(1).split())) <= 1024
    assert len(text.splitlines()) < 500
    for link in re.findall(r"\]\((?!http)([^)#]+)\)", text):
        assert (SKILL / link).is_file(), link


def test_people_see_where_the_data_comes_from() -> None:
    for page in (ROOT / "README.md", PLUGIN / "README.md", SKILL / "SKILL.md"):
        assert ATTRIBUTION in " ".join(page.read_text(encoding="utf-8").split()), page


def test_every_recording_named_in_the_documents_exists() -> None:
    named = {
        name
        for page in (ROOT / "docs").rglob("*.md")
        for name in re.findall(r"tests/(fixtures/[^`\s)]+\.json)", page.read_text("utf-8"))
    }
    assert named
    assert [name for name in sorted(named) if not (ROOT / "tests" / name).is_file()] == []


def test_one_module_alone_can_reach_the_network() -> None:
    able = {
        "asyncio",
        "ctypes",
        "ftplib",
        "http",
        "requests",
        "smtplib",
        "socket",
        "ssl",
        "subprocess",
        "webbrowser",
    }
    found = set()
    for file in sorted(PLUGIN.rglob("*.py")):
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            names = [alias.name for alias in node.names] if isinstance(node, ast.Import) else []
            if isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module, *(f"{node.module}.{alias.name}" for alias in node.names)]
            if any(name.split(".")[0] in able or name.startswith("urllib.request") for name in names):
                found.add(file.name)
    assert found == {"client.py"}
