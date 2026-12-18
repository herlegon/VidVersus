"""Colors, and the Qt stylesheet built from style.qss."""
from pathlib import Path
from string import Template

BGD = "#212224"
FONT = "#d4d4d8"
FIELD_BGD = "#2a2a2a"
TRACK = "#4a4a4a"
HOVER = "#3a3a3a"
ACCENT = "#5e7ce0"
PRESSED = "#5e5e5e"
STRONG = "#5070d4"
STRONG_HOVER = "#4c60b9"
VIEW_BGD = "#1c1d20"
TEXT = "#eeeeee"
TEXT_ACTIVE = "#ffffff"
TEXT_MUTED = "#a0a0a0"

RANGE = "#8a9eff"
PLAYHEAD = "#ff4040"
TICK = "#5a5a5a"
TICK_MINOR = "#4b4b4b"
BORDER_CHECKED = "#b0b0b0"


def load_stylesheet() -> str:
    template = Template(Path(__file__).with_name("style.qss").read_text(encoding="utf-8"))
    return template.substitute({k: v for k, v in globals().items() if k.isupper()})
