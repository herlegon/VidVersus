"""Loads the SVG files of the icons folder and tints them for the dark theme."""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from . import style

ICONS = Path(__file__).resolve().parent.parent / "icons"
SUFFIX = "_20dp_000000_FILL0_wght400_GRAD0_opsz20.svg"


def pixmap(name: str, size: int = 20, color: str = style.FONT, ratio: float = 2.0) -> QPixmap:
    result = QPixmap(round(size * ratio), round(size * ratio))
    result.fill(Qt.transparent)
    path = ICONS / f"{name}{SUFFIX}"
    if path.is_file():
        painter = QPainter(result)
        QSvgRenderer(str(path)).render(painter)
        painter.setCompositionMode(QPainter.CompositionMode_SourceIn)
        painter.fillRect(result.rect(), QColor(color))    # the source files are black
        painter.end()
    else:
        print(f"Missing icon: {path}")
    result.setDevicePixelRatio(ratio)
    return result


def icon(name: str) -> QIcon:
    return QIcon(pixmap(name))
