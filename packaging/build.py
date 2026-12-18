"""Build VidVersus on the current system (output in dist/).

Windows: portable .exe, plus the folder used by the installer.
Linux: AppImage (set APPIMAGETOOL to the appimagetool executable).
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

APP_ROOT_PATH = Path(__file__).resolve().parent.parent
PACKAGING_PATH = APP_ROOT_PATH / "packaging"
BUILD_PATH =  APP_ROOT_PATH / "build"
DIST_PATH = APP_ROOT_PATH / "dist"
WINDOWS = sys.platform == "win32"

if str(APP_ROOT_PATH) not in sys.path:
    sys.path.insert(0, str(APP_ROOT_PATH))

from app import __version__


def make_icon(path: Path):
    """Render the SVG logo to .ico or .png."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    _ = QGuiApplication.instance() or QGuiApplication(["icon", "-platform", "offscreen"])
    image = QImage(256, 256, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    QSvgRenderer(str(PACKAGING_PATH / "VidVersus.svg")).render(painter)
    painter.end()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not image.save(str(path)):
        sys.exit(f"Cannot write {path}")


def pyinstaller(name: str, mode: str, icon: Path):
    data = [
        (APP_ROOT_PATH / "icons", "icons"),
        (APP_ROOT_PATH / "app" / "style.qss", "app"),
        (APP_ROOT_PATH / "pyproject.toml", "."),
    ]
    command = [
        sys.executable,
        "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        mode,
        "--name", name,
        "--distpath", str(DIST_PATH),
        "--workpath", str(BUILD_PATH),
        "--specpath", str(BUILD_PATH),
        "--paths", str(APP_ROOT_PATH),
        "--hidden-import", "numpy"
    ]
    if WINDOWS:
        command += ["--icon", str(icon)]

    for source, target in data:
        command += ["--add-data", f"{source}{os.pathsep}{target}"]

    subprocess.run([*command, str(APP_ROOT_PATH / "VidVersus.py")], check=True)


def appimage(icon: Path):
    appdir = BUILD_PATH / "VidVersus.AppDir"
    shutil.rmtree(appdir, ignore_errors=True)
    shutil.copytree(DIST_PATH / "VidVersus", appdir / "usr" / "bin", symlinks=True)
    shutil.copy(
        PACKAGING_PATH / "vidversus.desktop",
        appdir / "io.github.herlegon.vidversus.desktop"
    )

    applications = appdir / "usr" / "share" / "applications"
    applications.mkdir(parents=True)
    shutil.copy(
        PACKAGING_PATH / "vidversus.desktop",
        applications/ "io.github.herlegon.vidversus.desktop",
    )

    metainfo = appdir / "usr" / "share" / "metainfo"
    metainfo.mkdir(parents=True)
    shutil.copy(
        PACKAGING_PATH / "vidversus.metainfo.xml",
        metainfo / "io.github.herlegon.vidversus.appdata.xml",
    )

    shutil.copy(icon, appdir / "VidVersus.png")
    (appdir / "AppRun").symlink_to("usr/bin/VidVersus")

    tool = os.environ.get("APPIMAGETOOL", "appimagetool")
    target = DIST_PATH / f"VidVersus-{__version__}-x86_64.AppImage"
    subprocess.run(
        [
            tool,
            "--appimage-extract-and-run",
            str(appdir),
            str(target)
        ],
        check=True,
        env={**os.environ, "ARCH": "x86_64"}
    )


def main():
    if not any((APP_ROOT_PATH / "icons").glob("*.svg")):
        sys.exit("The icons/ folder is missing or empty")

    icon = DIST_PATH / ("VidVersus.ico" if WINDOWS else "VidVersus.png")
    make_icon(icon)

    if WINDOWS:
        pyinstaller("VidVersus", "--onedir", icon)
        pyinstaller(f"VidVersus-{__version__}-portable", "--onefile", icon)

    else:
        pyinstaller("VidVersus", "--onedir", icon)
        appimage(icon)


if __name__ == "__main__":
    main()
