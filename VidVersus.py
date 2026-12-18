"""VidVersus: visual comparison of 1 to 6 videos (DNxHR, ProRes, H.264...).

pip install -r requirements.txt
python vidversus.py a.mxf b.mxf c.mxf
"""
import argparse
import os
import signal
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon

from app.config import MAX_VIDEOS
from app.main_window import MainWindow
from app.style import load_stylesheet


def expand(item: str) -> list[Path]:
    """Expand wildcards, which Windows shells leave untouched."""
    path = Path(item).expanduser()
    if path.exists():  # also keeps real names containing [ ]
        return [path]
    root = Path(path.anchor)
    return sorted(root.glob(str(path.relative_to(root))))


def parse_args() -> list[Path]:
    parser = argparse.ArgumentParser(description="VidVersus: visual comparison of videos.")
    parser.add_argument("videos", nargs="*", metavar="VIDEO",
                        help=f"up to {MAX_VIDEOS} video files (wildcards allowed)")
    paths = []
    for item in parser.parse_args().videos:
        found = expand(item)
        if not found:
            parser.error(f"file not found: {item}")
        paths += found
    if len(paths) > MAX_VIDEOS:
        parser.error(f"at most {MAX_VIDEOS} videos, got {len(paths)}")
    return paths


def main() -> int:
    paths = parse_args()

    # Set Windows AppUserModelID
    if os.name == 'nt':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("herlegon.vidversus.0.1.0")

    QApplication.setStyle("Fusion")
    app = QApplication(sys.argv[:1])
    app.setApplicationName("VidVersus")
    app.setApplicationDisplayName("VidVersus")
    app.setOrganizationName("Herlegon")
    app.setOrganizationDomain("herlegon.vidversus")
    icon_path = Path(__file__).resolve().parent / "icons" / "VidVersus.svg"
    app.setWindowIcon(QIcon(str(icon_path)))

    app.setStyleSheet(load_stylesheet())
    # Ctrl+C closes the window normally, so that preferences are saved
    signal.signal(signal.SIGINT, lambda *_: app.closeAllWindows())
    window = MainWindow(paths)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
