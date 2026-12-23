"""Stop a change of the plugin that would reach users under a version that is already released.

uv run python packaging/check_version.py    needs the tags of the repository
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
PLUGIN = "plugins/acuandata"


def git(*arguments: str) -> str:
    command = ["git", *arguments]
    return subprocess.run(command, cwd=ROOT, check=True, capture_output=True, text=True).stdout  # noqa: S603


def main() -> int:
    manifest = json.loads((ROOT / PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    tag = f"v{manifest['version']}"
    if not git("tag", "--list", tag).strip():
        print(f"{tag} is not released yet.")
        return 0
    changed = git("diff", "--name-only", tag, "--", PLUGIN).split()
    if not changed:
        print(f"The plugin is the same as {tag}.")
        return 0
    print(f"{tag} is released, but the plugin changed. Raise the version. Changed: {', '.join(changed)}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
