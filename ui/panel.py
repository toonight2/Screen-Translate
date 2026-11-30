from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config import TARGET_LABELS


class ControlPanel(QWidget):
    request = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Screen Translate")
        self.setFixedWidth(340)

        self.mode = QComboBox()
        self.mode.addItem("Весь екран", "full")
        self.mode.addItem("Область", "region")

        self.target = QComboBox()
        for code, label in TARGET_LABELS.items():
            self.target.addItem(label, code)

        self.do_translate = QCheckBox("Перекладати текст")
        self.do_translate.setChecked(True)

        self.status = QLabel(
            "Ctrl+Shift+S — знімок\n"
            "Ctrl+Shift+F — весь екран + переклад\n"
            "Ctrl+Shift+R — область + переклад\n"
            "Esc — скасувати виділення"
        )

        capture = QPushButton("Зробити знімок")
        capture.clicked.connect(lambda: self.request.emit(self.mode.currentData()))

        form = QVBoxLayout()
        form.addWidget(QLabel("Режим:"))
        form.addWidget(self.mode)
        form.addWidget(QLabel("Мова перекладу:"))
        form.addWidget(self.target)
        form.addWidget(self.do_translate)
        form.addWidget(capture)
        form.addStretch(1)
        form.addWidget(self.status)

        wrapper = QHBoxLayout(self)
        wrapper.addLayout(form)

    def set_status(self, text: str):
        self.status.setText(text)
