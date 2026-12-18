from pathlib import Path

from PySide6.QtCore import Qt, QPoint
from PySide6.QtWidgets import QComboBox, QLabel, QStyle, QStyleOptionComboBox, QStylePainter

from .icons import pixmap


class HistoryCombo(QComboBox):
    """Comparison history; the hovered entry lists its videos at once, left of the list."""
    def __init__(self):
        super().__init__()
        self.setFocusPolicy(Qt.NoFocus)
        self.setPlaceholderText("History")
        self.setFixedWidth(64)    # closed: the icon and the drop-down arrow only
        self.view().setMinimumWidth(220)
        self.setToolTip("History")
        self.icon_image = pixmap("history")
        self.tip = QLabel(self, Qt.ToolTip)
        self.tip.setObjectName("historyTip")
        self.tip.setTextFormat(Qt.PlainText)
        self.highlighted.connect(self.show_tip)

    def paintEvent(self, _):
        painter = QStylePainter(self)
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        option.currentText = ""
        painter.drawComplexControl(QStyle.CC_ComboBox, option)    # frame and arrow
        painter.drawPixmap(10, (self.height() - 20) // 2, self.icon_image)

    def show_tip(self, index):
        entry = self.itemData(index)
        if not entry:
            return
        self.tip.setText("\n".join(Path(f).name for f in entry["files"]))
        self.tip.adjustSize()
        view = self.view()
        row = view.visualRect(self.model().index(index, 0))
        top = view.viewport().mapToGlobal(row.topLeft()).y()
        left = view.window().mapToGlobal(QPoint(0, 0)).x() - self.tip.width() - 6
        self.tip.move(max(left, self.screen().availableGeometry().left()), top)
        self.tip.show()

    def hidePopup(self):
        self.tip.hide()
        super().hidePopup()
