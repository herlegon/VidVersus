import time
import uuid
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QPoint, QPointF, QSize, QEvent
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QButtonGroup, QComboBox, QApplication, QLabel, QFileDialog, QToolTip)

from .config import MAX_VIDEOS
from .icons import icon, pixmap
from .history_combo import HistoryCombo
from .preferences import Preferences
from .track import Timeline
from .video import Video
from .video_view import VideoView


class MainWindow(QMainWindow):
    def __init__(self, paths):
        super().__init__()
        self.setWindowTitle("VidVersus")
        self.setAcceptDrops(True)
        self.view, self.frame, self.job, self.playing, self.drawn = VideoView(), 0, None, False, None
        self.pool, self.workers = ThreadPoolExecutor(1), ThreadPoolExecutor(MAX_VIDEOS)
        self.prefs, self.session = Preferences(), uuid.uuid4().hex
        root = QWidget()
        lay, top, bar = QVBoxLayout(root), QHBoxLayout(), QHBoxLayout()

        def button(row, text, action, key=None, name=None):
            b = QPushButton(text)
            b.setFocusPolicy(Qt.NoFocus)
            if name:
                b.setObjectName(name)
            b.clicked.connect(lambda: action())
            row.addWidget(b)
            if key:
                QShortcut(QKeySequence(key), self, activated=action)
            return b

        def combo(items, current, action):
            c = QComboBox()
            c.addItems(items)
            c.setCurrentText(current)
            c.setFocusPolicy(Qt.NoFocus)
            c.textActivated.connect(action)
            bar.addWidget(c)
            return c

        self.side_tab = button(top, "", lambda: self.mode(False), name="tab")
        self.split_tab = button(top, "", lambda: self.mode(True), name="tab")
        self.side_tab.setCheckable(True)
        self.split_tab.setCheckable(True)
        top.addStretch()
        button(top, "Add media", self.open_dialog, "Ctrl+O", "add")
        self.recent = HistoryCombo()
        self.recent.activated.connect(self.open_recent)
        top.addWidget(self.recent)
        button(top, "New", self.new_comparison, "Ctrl+N")

        self.real_btn = button(bar, "", lambda: self.set_zoom("100%"))
        self.real_btn.setCheckable(True)
        self.real_btn.setChecked(True)
        self.fit_btn = button(bar, "", self.fit)
        self.fit_btn.setCheckable(True)
        self.zoom = combo(["50%", "100%", "200%", "400%"], "100%", self.set_zoom)
        self.zoom.setMinimumWidth(90)
        self.full_btn = button(bar, "", lambda: self.showNormal() if self.isFullScreen() else self.showFullScreen(), "F11")
        prev_btn = button(bar, "", lambda: self.step(-1), Qt.Key_Left)
        self.play_btn = button(bar, "", self.toggle, Qt.Key_Space)
        next_btn = button(bar, "", lambda: self.step(1), Qt.Key_Right)
        self.loop = button(bar, "", self.anchor)
        speed_icon = QLabel()
        speed_icon.setPixmap(pixmap("speed"))
        speed_icon.setToolTip("Playback speed")
        bar.addWidget(speed_icon)
        self.speed = combo(["0.1x", "0.25x", "0.5x", "1x", "2x"], "1x", lambda _: self.anchor())
        self.loop.setCheckable(True)
        self.loop.setChecked(True)
        bar.addStretch()
        self.timeline = Timeline(self.seek, self.set_range)
        QShortcut(QKeySequence("I"), self, activated=lambda: self.set_range("a", self.frame))
        QShortcut(QKeySequence("O"), self, activated=lambda: self.set_range("b", self.frame))
        QShortcut(QKeySequence("F"), self, activated=self.fit)
        for widget, name, tip in ((self.side_tab, "view_column", "Side-by-side"),
                                  (self.split_tab, "split_scene", "Split screen"),
                                  (self.real_btn, "view_real_size", "Zoom 100%"),
                                  (self.fit_btn, "aspect_ratio", "Fit (F)"),
                                  (self.full_btn, "fullscreen", "Full screen (F11)"),
                                  (prev_btn, "skip_previous", "Previous frame (Left)"),
                                  (self.play_btn, "play_pause", "Play / pause (Space)"),
                                  (next_btn, "skip_next", "Next frame (Right)"),
                                  (self.loop, "repeat", "Loop")):
            widget.setIcon(icon(name))
            widget.setIconSize(QSize(20, 20))
            widget.setToolTip(tip)

        lay.addLayout(top)
        lay.addWidget(self.view, 1)
        lay.addLayout(bar)
        row, readouts = QHBoxLayout(), QVBoxLayout()
        row.addWidget(self.timeline, 1)
        readouts.setSpacing(2)
        self.time_btn, self.frame_btn = QPushButton(), QPushButton()
        group = QButtonGroup(self)    # exclusive: ruler in h:m:s or in frames
        for b in (self.time_btn, self.frame_btn):
            b.setObjectName("readout")
            b.setCheckable(True)
            b.setFocusPolicy(Qt.NoFocus)
            b.setFixedWidth(180)
            group.addButton(b)
            readouts.addWidget(b)
        self.frame_btn.setChecked(True)
        self.frame_btn.toggled.connect(self.timeline.set_show_frames)
        row.addLayout(readouts)
        lay.addLayout(row)
        self.setCentralWidget(root)
        self.mode(False)
        self.timer = QTimer(self, interval=10, timeout=self.tick)
        self.timer.start()
        self.restore_window()
        self.show_readouts()
        self.refresh_history()
        self.load(paths)

    def load(self, paths):
        if paths and not self.view.videos:    # starting from an empty window
            self.session = uuid.uuid4().hex
            self.view.ref = None
            self.timeline.reset()
            self.seek(0)
        for path in paths:
            if len(self.view.videos) >= MAX_VIDEOS:
                break
            try:
                self.view.videos.append(Video(path))
            except Exception as e:
                QToolTip.showText(self.mapToGlobal(self.rect().center()), f"Cannot open {path}: {e}")
        if not self.view.videos:
            return
        last = max(v.count for v in self.view.videos) - 1
        self.timeline.set_total(last, self.view.videos[0].fps)
        self.view.update()
        self.show_readouts()
        self.remember()

    def open_dialog(self):
        names = QFileDialog.getOpenFileNames(self, "Add videos")[0]
        self.load([Path(n) for n in names])

    def dragEnterEvent(self, e):
        e.acceptProposedAction()

    def dropEvent(self, e):
        self.load([Path(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()])

    def mode(self, ab):
        self.view.ab = ab
        self.side_tab.setChecked(not ab)
        self.split_tab.setChecked(ab)
        self.view.update()

    def set_zoom(self, text):
        self.view.zoom = int(text[:-1]) / 100
        self.view.update()
        self.sync_zoom()

    def fit(self):
        self.view.fit()
        self.sync_zoom()

    def sync_zoom(self):
        """Reflect the view zoom, which the mouse wheel also changes."""
        zoom = self.view.zoom
        text = "Fit" if zoom is None else f"{zoom:.0%}"
        self.fit_btn.setChecked(zoom is None)
        self.real_btn.setChecked(zoom == 1.0)
        self.zoom.setPlaceholderText(text)
        self.zoom.setCurrentIndex(self.zoom.findText(text))

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange and hasattr(self, "full_btn"):
            self.full_btn.setIcon(icon("fullscreen_exit" if self.isFullScreen() else "fullscreen"))

    def set_range(self, which, n):
        r = self.timeline
        if which == "a":
            r.a = min(n, r.b)
        else:
            r.b = max(n, r.a)
        r.update()
        self.seek(self.frame)

    def anchor(self):
        self.t0, self.f0 = time.monotonic(), self.frame

    def toggle(self):
        self.playing = not self.playing and bool(self.view.videos)
        if self.playing and not self.timeline.a <= self.frame < self.timeline.b:
            self.frame = self.timeline.a
        self.anchor()

    def step(self, d):
        if self.playing:
            self.toggle()
        self.seek(self.frame + d)

    def seek(self, n):
        self.frame = max(self.timeline.a, min(n, self.timeline.b))
        self.timeline.set_pos(self.frame)
        self.anchor()
        self.show_readouts()

    def advance(self, fps):
        a, b = self.timeline.a, self.timeline.b
        k = self.f0 - a + int((time.monotonic() - self.t0) * fps * float(self.speed.currentText()[:-1]))
        length = b - a
        if not 0 <= self.f0 - a <= length:    # playhead left outside the new range
            k -= self.f0 - a
        if not self.loop.isChecked():
            if k >= length:
                self.toggle()
            return a + max(0, min(k, length))
        return a + k % (length + 1)

    def show_readouts(self):
        fps = self.view.videos[0].fps if self.view.videos else 25
        clock = lambda n: f"{int(n / fps // 60):02d}:{n / fps % 60:05.2f}"
        self.time_btn.setText(f"{clock(self.frame)} / {clock(self.timeline.total)}")
        self.frame_btn.setText(f"{self.frame} / {self.timeline.total}")

    def snapshot(self) -> dict:
        view, line = self.view, self.timeline
        return {"id": self.session, "saved": datetime.now().isoformat(timespec="seconds"),
                "files": [str(v.path.resolve()) for v in view.videos],
                "in": line.a, "out": line.b, "pos": self.frame,
                "ref": str(view.ref.path.resolve()) if view.ref in view.videos else None,
                "split": view.ab, "wipe": view.wipe, "zoom": view.zoom,
                "pan": [view.pan.x(), view.pan.y()],
                "speed": self.speed.currentText(), "loop": self.loop.isChecked(),
                "frames": self.frame_btn.isChecked()}

    def remember(self):
        if self.view.videos:
            self.prefs.remember(self.snapshot())
            self.prefs.save()
            self.refresh_history()

    def refresh_history(self):
        self.recent.clear()
        for entry in self.prefs.available():
            count = len(entry["files"])
            clock = entry.get("saved", "")[11:19] or "--:--:--"
            self.recent.addItem(f"{clock} | {count} video{'s' if count > 1 else ''}", entry)
        self.recent.setCurrentIndex(-1)

    def clear(self):
        if self.playing:
            self.toggle()
        self.view.videos, self.view.ref, self.drawn = [], None, None
        self.timeline.reset()
        self.seek(0)
        self.view.update()

    def new_comparison(self):
        self.remember()
        self.clear()
        self.mode(False)
        self.view.wipe = 0.5
        self.view.zoom, self.view.pan = 1.0, QPointF()
        self.sync_zoom()
        self.speed.setCurrentText("1x")
        self.loop.setChecked(True)
        self.frame_btn.setChecked(True)
        self.recent.setCurrentIndex(-1)

    def open_recent(self, index):
        entry = self.recent.itemData(index)
        self.remember()
        self.clear()
        self.load([Path(f) for f in entry["files"]])
        self.session = entry["id"]
        view, line = self.view, self.timeline
        line.a = min(entry.get("in", 0), line.total)
        line.b = max(line.a, min(entry.get("out", line.total), line.total))
        line.update()
        view.ref = next((v for v in view.videos if str(v.path.resolve()) == entry.get("ref")), None)
        self.mode(entry.get("split", False))
        view.wipe, view.zoom = entry.get("wipe", 0.5), entry.get("zoom", 1.0)
        view.pan = QPointF(*entry.get("pan", (0, 0)))
        self.sync_zoom()
        self.speed.setCurrentText(entry.get("speed", "1x"))
        self.loop.setChecked(entry.get("loop", True))
        (self.frame_btn if entry.get("frames", True) else self.time_btn).setChecked(True)
        self.seek(entry.get("pos", 0))
        self.remember()

    def restore_window(self):
        w = self.prefs.window
        self.resize(w.get("width", 1600), w.get("height", 900))
        if "x" in w and QApplication.screenAt(QPoint(w["x"] + 50, w["y"] + 20)):
            self.move(w["x"], w["y"])    # only if that screen is still there
        if w.get("maximized"):
            self.setWindowState(Qt.WindowMaximized)

    def closeEvent(self, event):
        maximized = self.isMaximized()
        rect = self.normalGeometry() if maximized or self.isFullScreen() else None
        self.prefs.window = {"x": rect.x() if rect else self.x(), "y": rect.y() if rect else self.y(),
                             "width": rect.width() if rect else self.width(),
                             "height": rect.height() if rect else self.height(), "maximized": maximized}
        self.remember()
        self.prefs.save()
        super().closeEvent(event)

    def tick(self):
        vids = list(self.view.videos)
        if not vids or (self.job and not self.job.done()):
            return
        if self.job and self.job.exception():
            print(self.job.exception())
        fps = vids[0].fps
        state = [(v, v.pos) for v in vids]
        if state != self.drawn:
            self.drawn = state
            self.view.update()
        if self.playing:
            self.frame = self.advance(fps)
        self.timeline.set_pos(self.frame)
        self.show_readouts()
        self.sync_zoom()
        targets = [(v, round(self.frame / fps * v.fps)) for v in vids]
        self.job = self.pool.submit(lambda: list(self.workers.map(lambda x: x[0].get(x[1]), targets)))
