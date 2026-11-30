from PyQt6.QtCore import QRect, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QApplication, QWidget


class SelectionOverlay(QWidget):
    selected = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self._geometry = QApplication.primaryScreen().virtualGeometry()
        self.setGeometry(self._geometry)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self._start = None
        self._current = None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 110))
        if self._start is not None and self._current is not None:
            rect = QRect(self._start, self._current).normalized()
            painter.fillRect(rect, QColor(255, 255, 255, 45))
            painter.setPen(QPen(QColor(230, 70, 70), 2, Qt.PenStyle.DashLine))
            painter.drawRect(rect)

    def mousePressEvent(self, event):
        self._start = event.position().toPoint()
        self._current = self._start

    def mouseMoveEvent(self, event):
        if self._start is not None:
            self._current = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event):
        if self._start is None:
            return
        local = QRect(self._start, event.position().toPoint()).normalized()
        self._start = None
        self._current = None
        self.update()
        if local.width() > 5 and local.height() > 5:
            self.selected.emit(local.translated(self._geometry.topLeft()))
        else:
            self.selected.emit(None)
        self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.selected.emit(None)
            self.close()
