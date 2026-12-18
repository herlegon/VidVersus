from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import QWidget, QToolTip, QMenu

from . import style
from .icons import pixmap
from .config import STRIP


class VideoView(QWidget):
    """Video columns (or A/B split) with the file names underneath."""
    def __init__(self):
        super().__init__()
        self.videos, self.ab, self.wipe = [], False, 0.5
        self.zoom, self.pan = 1.0, QPointF()       # zoom None = fit
        self.last, self.action, self.crosses = None, None, []
        self.arrows = None                         # split handle pixmaps
        self.ref, self.badges = None, []          # reference video for display size
        self.target, self.press_x = None, 0       # drop column
        self.setMinimumSize(800, 400)
        self.setMouseTracking(True)

    def fit(self):
        self.zoom, self.pan = None, QPointF()
        self.update()

    def split_on(self):
        return self.ab and len(self.videos) > 1

    def shown(self):
        return self.videos[:2] if self.split_on() else self.videos

    def column(self, x):
        n = len(self.shown())
        return max(0, min(n - 1, int(x * n / self.width())))

    def size_of(self, v):
        """Size at 100%: the reference width and height if set, otherwise the video's own."""
        if self.ref in self.videos and self.ref.img is not None:
            v = self.ref
        return v.img.width(), v.img.height()

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(style.VIEW_BGD))
        self.crosses, self.badges = [], []
        if not self.videos:
            p.drawText(self.rect(), Qt.AlignCenter, "Drop videos here, or click Add media")
            return
        ab, vids, height = self.split_on(), self.shown(), self.height() - STRIP
        col, x = self.width() / len(vids), self.wipe * self.width()
        limit_x = limit_y = 0.0
        for i, v in enumerate(vids):
            cell = QRectF(i * col + 2, 0, col - 4, height)
            area, clip = cell, cell
            if ab:
                area = QRectF(0, 0, self.width(), height)
                clip = QRectF(x if i else 0, 0, self.width() - x if i else x, height)
            if v.img is not None:
                bw, bh = self.size_of(v)
                s = (self.zoom / self.devicePixelRatioF() if self.zoom else
                     min(area.width() / bw, area.height() / bh))
                w, h = bw * s, bh * s
                # pan only as far as the image overflows: its edges never leave the border
                lx, ly = max(0.0, (w - area.width()) / 2), max(0.0, (h - area.height()) / 2)
                limit_x, limit_y = max(limit_x, lx), max(limit_y, ly)
                c = area.center() + QPointF(max(-lx, min(lx, self.pan.x())), max(-ly, min(ly, self.pan.y())))
                p.save()
                p.setClipRect(clip)
                p.setRenderHint(QPainter.SmoothPixmapTransform, max(w / v.img.width(), h / v.img.height()) < 2)
                p.drawImage(QRectF(c.x() - w / 2, c.y() - h / 2, w, h), v.img)
                p.restore()
            name = p.fontMetrics().elidedText(v.name, Qt.ElideMiddle, int(col - 120))
            badge = QRectF(i * col + 8, height + 11, 38, 22)
            active = v is self.ref
            p.setPen(QPen(QColor(style.ACCENT if active else style.TRACK), 1))
            p.setBrush(QColor(style.ACCENT) if active else Qt.NoBrush)
            p.drawRoundedRect(badge, 6, 6)
            p.setPen(QColor(style.TEXT_ACTIVE if active else style.TEXT_MUTED))
            p.drawText(badge, Qt.AlignCenter, "REF")
            self.badges.append((badge, v))
            field = QRectF(i * col + 52, height + 8, p.fontMetrics().horizontalAdvance(name) + 34, 28)
            p.setPen(QPen(QColor(style.TRACK), 1))
            p.setBrush(QColor(style.FIELD_BGD))
            p.drawRoundedRect(field, 8, 8)
            p.setPen(QColor(style.TEXT))
            p.drawText(field.adjusted(10, 0, 0, 0), Qt.AlignVCenter, name)
            p.drawText(field.adjusted(0, 0, -8, 0), Qt.AlignVCenter | Qt.AlignRight, "\u25be")
            cross = QRectF((i + 1) * col - 30, height + 10, 24, 24)
            p.drawText(cross, Qt.AlignCenter, "\u2715")
            self.crosses.append((cross, v))
        if self.target is not None and self.target != self.action:    # drop marker
            p.setPen(QPen(QColor(style.ACCENT), 3))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(self.target * col + 2, 2, col - 4, self.height() - 4))
        # drop any overshoot so that dragging back responds at once
        if all(v.img is not None for v in vids):
            self.pan = QPointF(max(-limit_x, min(limit_x, self.pan.x())), max(-limit_y, min(limit_y, self.pan.y())))
        if ab:
            p.setPen(QPen(QColor(style.ACCENT), 2))
            p.drawLine(QPointF(x, 0), QPointF(x, height))
            ratio = self.devicePixelRatioF()
            if self.arrows is None or self.arrows[0].devicePixelRatio() != ratio:    # built once
                self.arrows = [pixmap(f"keyboard_arrow_{side}", 28, style.TEXT_ACTIVE, ratio)
                               for side in ("left", "right")]
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(style.ACCENT))
            for arrow, left in zip(self.arrows, (x - 30, x + 2)):
                p.drawRoundedRect(QRectF(left, height / 2 - 16, 28, 32), 6, 6)
                p.drawPixmap(QPointF(left, height / 2 - 14), arrow)

    def wheelEvent(self, e):
        if not self.videos or self.videos[0].img is None:
            return
        v, n = self.videos[0], 1 if self.split_on() else len(self.videos)
        bw, bh = self.size_of(v)
        z = self.zoom or min(self.width() / n / bw, (self.height() - STRIP) / bh) * self.devicePixelRatioF()
        self.zoom = max(0.05, min(32, z * (1.25 if e.angleDelta().y() > 0 else 0.8)))
        self.update()

    def mousePressEvent(self, e):
        pos = e.position()
        for rect, v in self.badges:
            if rect.contains(pos):
                self.ref = None if v is self.ref else v
                self.pan = QPointF()
                self.update()
                return
        for rect, v in self.crosses:
            if rect.contains(pos):
                self.videos.remove(v)
                if v is self.ref:
                    self.ref = None
                self.update()
                return
        if not self.videos:
            return
        self.last = pos
        if pos.y() > self.height() - STRIP:
            self.action = self.column(pos.x())      # click = list, drag = move
            self.press_x = pos.x()
        elif self.split_on() and abs(pos.x() - self.wipe * self.width()) < 30:
            self.action = "wipe"
        else:
            self.action = "pan"

    def mouseMoveEvent(self, e):
        pos = e.position()
        if self.action == "wipe":
            self.wipe = max(0.0, min(1.0, pos.x() / self.width()))
        elif isinstance(self.action, int):
            if self.target is None and abs(pos.x() - self.press_x) < 8:
                return
            self.target = self.column(pos.x())
            self.setCursor(Qt.ClosedHandCursor)
        elif self.action == "pan":
            self.pan += pos - self.last
            self.last = pos
        elif self.action is None and self.videos and pos.y() > self.height() - STRIP:
            QToolTip.showText(e.globalPosition().toPoint(), self.shown()[self.column(pos.x())].name, self)
        self.update()

    def mouseReleaseEvent(self, e):
        if isinstance(self.action, int) and self.videos:
            if self.target is None:
                self.choose(self.action)
            else:
                self.videos.insert(self.column(e.position().x()), self.videos.pop(self.action))
        self.action = self.target = None
        self.unsetCursor()
        self.update()

    def choose(self, i):
        """List of loaded videos: the chosen one swaps places with column i."""
        self.menu = QMenu(self)
        current = self.videos[i]
        for v in self.videos:
            act = self.menu.addAction(v.name)
            act.setCheckable(True)
            act.setChecked(v is current)
            act.triggered.connect(lambda _, v=v: self.swap(current, v))
        x = i * self.width() / len(self.shown()) + 52
        self.menu.popup(self.mapToGlobal(QPointF(x, self.height() - STRIP + 8).toPoint()))

    def swap(self, a, b):
        i, j = self.videos.index(a), self.videos.index(b)
        self.videos[i], self.videos[j] = b, a
        self.update()
