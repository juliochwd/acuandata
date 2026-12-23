"""Build the files people install by hand: the Claude Desktop extension and the skill archive.

uv run python packaging/build.py    writes dist/acuandata-<version>.mcpb and dist/riset-bps-<version>.zip
"""

import json
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
PLUGIN = ROOT / "plugins" / "acuandata"
SKILL = PLUGIN / "skills" / "riset-bps"
DIST = ROOT / "dist"
NOT_IN_EXTENSION = {".claude-plugin", ".mcp.json", "plugin.json", "mcp.json", "evals"}
PYTHON = ">=3.9"
PROJECT = """\
[project]
name = "acuandata"
version = "{version}"
requires-python = "{python}"
dependencies = []
"""


def tracked(folder: Path) -> list[Path]:
    """Only files git knows, so nothing private or temporary can slip into a package."""
    listed = subprocess.run(["git", "ls-files", "-z", "."], cwd=folder, check=True, capture_output=True)
    return [Path(name) for name in listed.stdout.decode().split("\0") if name]


def extension_manifest() -> dict[str, object]:
    plugin = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    return {
        "manifest_version": "0.4",
        "name": plugin["name"],
        "display_name": plugin["displayName"],
        "version": plugin["version"],
        "description": plugin["description"],
        "long_description": (PLUGIN / "README.md").read_text(encoding="utf-8"),
        "author": plugin["author"],
        "repository": {"type": "git", "url": plugin["repository"]},
        "homepage": plugin["homepage"],
        "documentation": plugin["documentationUrl"],
        "support": plugin["supportUrl"],
        "privacy_policies": [plugin["privacyPolicyUrl"]],
        "license": plugin["license"],
        "icon": "icon.png",
        "keywords": plugin["keywords"],
        "server": {
            "type": "uv",
            "entry_point": "server.py",
            "mcp_config": {
                "command": "uv",
                "args": ["run", "--no-project", "--python", PYTHON, "${__dirname}/server.py"],
                "env": {
                    "BPS_API_KEY": "${user_config.bps_api_key}",
                    "ACUANDATA_OUTPUT_DIR": "${user_config.output_folder}",
                },
            },
        },
        "user_config": {
            "bps_api_key": {
                **{k: v for k, v in plugin["userConfig"]["bps_api_key"].items() if k != "default"},
                "required": True,
            },
            "output_folder": {
                "type": "directory",
                "title": "Folder for saved datasets",
                "description": "CSV files with their source records are written here and nowhere else.",
                "default": "${HOME}/Documents/AcuanData",
                "required": False,
            },
        },
        "compatibility": {"platforms": ["darwin", "win32", "linux"]},
    }


def main() -> None:
    DIST.mkdir(exist_ok=True)
    manifest = extension_manifest()
    version = manifest["version"]
    with zipfile.ZipFile(DIST / f"acuandata-{version}.mcpb", "w", zipfile.ZIP_DEFLATED) as extension:
        extension.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        # Claude Desktop brings Python along for extensions of the type uv, which must declare what they need.
        extension.writestr("pyproject.toml", PROJECT.format(version=version, python=PYTHON))
        extension.write(PLUGIN / ".claude-plugin" / "icon.png", "icon.png")
        for path in tracked(PLUGIN):
            if path.parts[0] not in NOT_IN_EXTENSION:
                extension.write(PLUGIN / path, path.as_posix())
    with zipfile.ZipFile(DIST / f"riset-bps-{version}.zip", "w", zipfile.ZIP_DEFLATED) as skill:
        for path in tracked(SKILL):
            skill.write(SKILL / path, f"riset-bps/{path.as_posix()}")
    for package in sorted(DIST.glob(f"*{version}*")):
        print(package.relative_to(ROOT), package.stat().st_size)


if __name__ == "__main__":
    main()
