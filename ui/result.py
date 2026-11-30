import io
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont
from PyQt6.QtCore import QEvent, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config import FONT_PATHS, OUTPUT_DIR, TEXT_BG, TEXT_FG


def load_font(size: int):
    for path in FONT_PATHS:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def wrap_text(text: str, font, max_width: int, draw) -> list[str]:
    lines = []
    for paragraph in text.split("\n"):
        current = ""
        for word in paragraph.split():
            candidate = f"{current} {word}".strip()
            if not current or draw.textlength(candidate, font=font) <= max_width:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def render_translated(image, blocks, translations):
    base = image.convert("RGBA")
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for block, text in zip(blocks, translations):
        left, top, right, bottom = block.box
        width = max(40, right - left)
        height = max(16, bottom - top)
        size = max(12, int(height * 0.85))
        font = load_font(size)
        lines = wrap_text(text, font, width, draw)
        while len(lines) * (size + 3) > max(height, size * 2) and size > 10:
            size -= 1
            font = load_font(size)
            lines = wrap_text(text, font, width, draw)
        box_height = max(height, len(lines) * (size + 4) + 6)
        draw.rectangle(
            (left - 2, top - 2, left + width + 2, top + box_height + 2),
            fill=TEXT_BG,
        )
        draw.multiline_text(
            (left, top), "\n".join(lines), font=font, fill=TEXT_FG, spacing=2
        )
    return Image.alpha_composite(base, layer).convert("RGB")


class ResultWindow(QWidget):
    def __init__(self, image, pairs, boxes=None, parent=None):
        super().__init__(parent)
        self.image = image
        self._pairs = pairs
        self.boxes = boxes or []
        self.selected = set(range(len(pairs)))
        self._scale = 1.0
        self._updating = False
        self.setWindowTitle("Результат")
        self.resize(900, 650)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        self._pixmap = QPixmap()
        self._pixmap.loadFromData(buffer.getvalue())

        self.view = QLabel()
        self.view.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.view.installEventFilter(self)
        self._refresh_pixmap()

        self.pairs = QListWidget()
        for original, translated in pairs:
            item = QListWidgetItem(f"{original}\n→ {translated}")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
            self.pairs.addItem(item)
        if not pairs:
            self.pairs.hide()
        else:
            self.pairs.itemChanged.connect(self.on_item_changed)

        hint = QLabel("Клікніть по тексту на знімку або в списку, щоб вибрати рядки")
        save = QPushButton("Зберегти")
        save.clicked.connect(self.save)
        copy_image = QPushButton("Копіювати знімок")
        copy_image.clicked.connect(self.copy_image)
        copy_text = QPushButton("Копіювати вибраний текст")
        copy_text.clicked.connect(self.copy_text)
        close = QPushButton("Закрити")
        close.clicked.connect(self.close)

        buttons = QHBoxLayout()
        buttons.addWidget(save)
        buttons.addWidget(copy_image)
        buttons.addWidget(copy_text)
        buttons.addStretch(1)
        buttons.addWidget(close)

        layout = QVBoxLayout(self)
        layout.addWidget(self.view, 4)
        layout.addWidget(hint)
        layout.addWidget(self.pairs, 1)
        layout.addLayout(buttons)

    def _scaled_pixmap(self):
        area = self.view.size() if hasattr(self, "view") else self.size()
        width = max(1, area.width() - 20)
        height = max(1, area.height() - 20)
        scaled = self._pixmap.scaled(
            width,
            height,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        return scaled, scaled.width() / max(1, self.image.width)

    def _refresh_pixmap(self):
        pixmap, scale = self._scaled_pixmap()
        self._scale = scale
        if self.boxes and self.selected:
            painter = QPainter(pixmap)
            painter.setPen(QPen(QColor(255, 200, 40), 2))
            painter.setBrush(QColor(255, 200, 40, 55))
            for index in self.selected:
                if index >= len(self.boxes):
                    continue
                left, top, right, bottom = self.boxes[index]
                painter.drawRect(
                    QRectF(
                        left * scale,
                        top * scale,
                        (right - left) * scale,
                        (bottom - top) * scale,
                    )
                )
            painter.end()
        self.view.setPixmap(pixmap)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "view"):
            self._refresh_pixmap()

    def eventFilter(self, obj, event):
        if obj is self.view and event.type() == QEvent.Type.MouseButtonPress:
            pixmap = self.view.pixmap()
            if pixmap is not None and self.boxes:
                offset_x = (self.view.width() - pixmap.width()) / 2
                offset_y = (self.view.height() - pixmap.height()) / 2
                x = (event.position().x() - offset_x) / self._scale
                y = (event.position().y() - offset_y) / self._scale
                for index, (left, top, right, bottom) in enumerate(self.boxes):
                    if left <= x <= right and top <= y <= bottom:
                        self.toggle(index)
                        return True
            return True
        return super().eventFilter(obj, event)

    def toggle(self, index):
        if index in self.selected:
            self.selected.remove(index)
        else:
            self.selected.add(index)
        self._updating = True
        self.pairs.item(index).setCheckState(
            Qt.CheckState.Checked
            if index in self.selected
            else Qt.CheckState.Unchecked
        )
        self._updating = False
        self._refresh_pixmap()

    def on_item_changed(self, item):
        if self._updating:
            return
        index = self.pairs.row(item)
        if item.checkState() == Qt.CheckState.Checked:
            self.selected.add(index)
        else:
            self.selected.discard(index)
        self._refresh_pixmap()

    def save(self):
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        path = OUTPUT_DIR / f"screen_{datetime.now():%Y%m%d_%H%M%S}.png"
        self.image.save(path)
        self.setWindowTitle(f"Збережено: {path}")

    def copy_image(self):
        QApplication.clipboard().setImage(self._pixmap.toImage())
        self.setWindowTitle("Знімок у буфері обміну")

    def copy_text(self):
        lines = [
            f"{original}\n{translated}"
            for index, (original, translated) in enumerate(self._pairs)
            if index in self.selected
        ]
        if lines:
            QApplication.clipboard().setText("\n\n".join(lines))
