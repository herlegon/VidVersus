from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QColor, QPixmap, QPolygonF
from PySide6.QtWidgets import QWidget

from . import style

MARGIN = 40   # room for the first and last labels
LINE = 30     # y of the timeline
STEPS = (0.1, 0.2, 0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 1800, 3600)
FRAME_STEPS = (1, 2, 5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 50000)

# Shapes are built once around (0, 0), then only translated when painting
PLAYHEAD = QPolygonF([QPointF(-6, -11), QPointF(6, -11), QPointF(0, 0)])
IN_HANDLE = QPolygonF([QPointF(0, 4), QPointF(0, 16), QPointF(-12, 16)])
OUT_HANDLE = QPolygonF([QPointF(0, 4), QPointF(12, 16), QPointF(0, 16)])


class Timeline(QWidget):
    """Ruler, playhead and In/Out range. All positions are frame numbers."""
    def __init__(self, on_seek, on_range):
        super().__init__()
        self.on_seek, self.on_range = on_seek, on_range
        self.total, self.fps = 0, 25.0
        self.pos, self.a, self.b = 0, 0, 0
        self.drag, self.ruler = None, None
        self.show_frames = True
        self.setFixedHeight(52)

    def set_total(self, total, fps):
        keep_out = self.total and self.b < self.total
        self.b = min(self.b, total) if keep_out else total
        self.a, self.pos = min(self.a, self.b), min(self.pos, total)
        self.total, self.fps, self.ruler = total, fps, None
        self.update()

    def reset(self):
        self.total, self.pos, self.a, self.b, self.ruler = 0, 0, 0, 0, None
        self.update()

    def set_show_frames(self, on):
        self.show_frames, self.ruler = on, None
        self.update()

    def set_pos(self, n):
        if n != self.pos:
            self.pos = n
            self.update()

    def x(self, n):
        return MARGIN + (self.width() - 2 * MARGIN) * n / max(1, self.total)

    def frame_at(self, x):
        n = round((x - MARGIN) * self.total / max(1, self.width() - 2 * MARGIN))
        return max(0, min(self.total, n))

    def draw_ruler(self):
        """Background, ticks and labels: cached until the size or duration changes."""
        ratio = self.devicePixelRatioF()
        self.ruler = QPixmap(self.size() * ratio)
        self.ruler.setDevicePixelRatio(ratio)
        self.ruler.fill(Qt.transparent)
        p = QPainter(self.ruler)
        font = p.font()
        font.setPixelSize(11)
        p.setFont(font)
        unit = 1 if self.show_frames else self.fps    # frames per ruler unit
        steps = FRAME_STEPS if self.show_frames else STEPS
        span = self.total / unit
        px_per_unit = (self.width() - 2 * MARGIN) / max(span, 0.001)
        step = next((s for s in steps if s * px_per_unit >= 80), steps[-1])
        minor = step / 5 if not self.show_frames or step >= 5 else step
        for i in range(int(span / minor) + 1):
            value = i * minor
            x = int(self.x(value * unit))
            major = i % round(step / minor) == 0
            p.setPen(QColor(style.TICK if major else style.TICK_MINOR))
            p.drawLine(x, LINE - 4, x, LINE - (12 if major else 8))
            if major:
                p.setPen(QColor(style.FONT))
                text = f"{value:.0f}" if self.show_frames else f"{int(value // 60)}:{value % 60:04.1f}"
                p.drawText(QRectF(x - 40, 0, 80, LINE - 14), Qt.AlignCenter, text)
        p.fillRect(QRectF(MARGIN, LINE, self.width() - 2 * MARGIN, 4), QColor(style.TRACK))
        p.end()

    def resizeEvent(self, _):
        self.ruler = None

    def paintEvent(self, _):
        if self.ruler is None or self.ruler.devicePixelRatio() != self.devicePixelRatioF():
            self.draw_ruler()
        p = QPainter(self)
        p.drawPixmap(0, 0, self.ruler)
        p.setRenderHint(QPainter.Antialiasing)
        # without any video, the Out handle rests at the far right
        start, end = self.x(self.a), self.x(self.b) if self.total else self.width() - MARGIN
        p.fillRect(QRectF(start, LINE, end - start, 4), QColor(style.RANGE))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(style.ACCENT))
        for shape, x in ((IN_HANDLE, start), (OUT_HANDLE, end)):
            p.drawPolygon(shape.translated(x, LINE))
        p.setBrush(QColor(style.PLAYHEAD))
        p.drawPolygon(PLAYHEAD.translated(self.x(self.pos), LINE))

    def mousePressEvent(self, e):
        x, y = e.position().x(), e.position().y()
        self.drag = "pos"
        if y > LINE + 4:    # lower area: handles, on their own side of the point
            if abs(x - (self.x(self.a) - 6)) <= 10:
                self.drag = "a"
            elif abs(x - (self.x(self.b) + 6)) <= 10:
                self.drag = "b"
        self.mouseMoveEvent(e)

    def mouseMoveEvent(self, e):
        n = self.frame_at(e.position().x())
        if self.drag == "pos":
            self.on_seek(n)
        elif self.drag:
            self.on_range(self.drag, n)

    def mouseReleaseEvent(self, _):
        self.drag = None
