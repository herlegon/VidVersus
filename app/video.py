from pathlib import Path

import av
from PySide6.QtGui import QImage


class Video:
    """One video stream with frame-accurate access."""

    def __init__(self, path: Path):
        self.path = path
        self.name = path.name
        self.box = av.open(str(path))
        self.st = self.box.streams.video[0]
        self.st.codec_context.thread_type = "AUTO"
        self.fps = float(self.st.average_rate or 25)
        if self.st.duration:
            dur = float(self.st.duration * self.st.time_base)
        else:
            dur = self.box.duration / av.time_base
        self.count = self.st.frames or max(1, round(dur * self.fps))
        self.start = float((self.st.start_time or 0) * self.st.time_base)
        self.pos, self.img, self.gen = -1, None, None

    def index(self, f):
        return round((float(f.pts * f.time_base) - self.start) * self.fps)

    def get(self, n):
        n = max(0, min(n, self.count - 1))
        if n == self.pos:
            return
        if self.gen is None or n < self.pos or n > self.pos + 4:
            t = self.start + n / self.fps
            self.box.seek(int(t / self.st.time_base), stream=self.st)
            self.gen = self.box.decode(self.st)
        for f in self.gen:
            if self.index(f) >= n:
                self.pos = n
                self.img = self.to_qimage(f)
                return

    def to_qimage(self, f):
        # If untagged: Rec.709 for HD and above, otherwise 601
        space = int(f.colorspace)
        if space not in (1, 5, 6, 7):
            space = 1 if f.height >= 720 else 5
        rgb = f.reformat(format="rgb24", src_colorspace=space).to_ndarray()
        h, w = rgb.shape[:2]
        return QImage(rgb.tobytes(), w, h, 3 * w, QImage.Format_RGB888).copy()
