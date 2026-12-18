import json
import os
import sys
from pathlib import Path

HISTORY = 5


def config_file() -> Path:
    if sys.platform == "win32":
        root = os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming"
    else:
        root = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(root) / "vidversus" / "preferences.json"


class Preferences:
    """Window geometry and the last comparisons, stored as JSON."""
    def __init__(self, path: Path | None = None):
        self.path = path or config_file()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.window, self.history = dict(data["window"]), list(data["history"])
        except (OSError, ValueError, KeyError, TypeError):
            self.window, self.history = {}, []

    def remember(self, entry: dict):
        """Put the comparison first, replacing its older version or one with the same files."""
        others = [e for e in self.history
                  if e["id"] != entry["id"] and sorted(e["files"]) != sorted(entry["files"])]
        self.history = [entry, *others][:HISTORY]

    def available(self) -> list[dict]:
        """Comparisons whose files all still exist."""
        return [e for e in self.history if all(Path(f).is_file() for f in e["files"])]

    def save(self):
        data = {"window": self.window, "history": self.history}
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp = self.path.with_suffix(".tmp")
            temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
            temp.replace(self.path)
        except OSError as error:
            print(f"Cannot save preferences: {error}", file=sys.stderr)
