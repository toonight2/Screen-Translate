import ctypes
import sys
from ctypes import wintypes

from PyQt6.QtCore import (
    QAbstractNativeEventFilter,
    QObject,
    QRunnable,
    Qt,
    QThreadPool,
    QTimer,
    pyqtSignal,
)
from PyQt6.QtWidgets import QApplication, QLabel, QMessageBox

from capture import grab_screen
from config import CAPTURE_DELAY_MS
from ocr import extract_text
from translate import translate_texts
from ui.overlay import SelectionOverlay
from ui.panel import ControlPanel
from ui.result import ResultWindow, render_translated

WM_HOTKEY = 0x0312
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
HOTKEY_KEYS = {"panel": 0x53, "full": 0x46, "region": 0x52}


class HotkeyFilter(QAbstractNativeEventFilter):
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        self.ids = {}
        user32 = ctypes.windll.user32
        for index, (name, key) in enumerate(HOTKEY_KEYS.items(), start=1):
            if user32.RegisterHotKey(None, index, MOD_CONTROL | MOD_SHIFT, key):
                self.ids[index] = name

    def nativeEventFilter(self, eventType, message):
        if eventType == "windows_generic_MSG":
            msg = ctypes.cast(int(message), ctypes.POINTER(wintypes.MSG)).contents
            if msg.message == WM_HOTKEY:
                name = self.ids.get(msg.wParam)
                if name:
                    self.callback(name)
                    return True, 0
        return False, 0

    def unregister(self):
        for hotkey_id in self.ids:
            ctypes.windll.user32.UnregisterHotKey(None, hotkey_id)
        self.ids.clear()


class ProgressWindow(QLabel):
    def __init__(self):
        super().__init__("Обробка знімка...")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setStyleSheet(
            "background: #20242c; color: white; padding: 12px; border-radius: 6px;"
        )
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def show_centered(self):
        self.show()
        self.raise_()
        center = QApplication.primaryScreen().geometry().center()
        self.move(center - self.rect().center())


class Signals(QObject):
    done = pyqtSignal(object, list, list, str)


class CaptureTask(QRunnable):
    def __init__(self, region, do_translate, target, signals):
        super().__init__()
        self.region = region
        self.do_translate = do_translate
        self.target = target
        self.signals = signals

    def run(self):
        try:
            image = grab_screen(self.region)
            pairs = []
            boxes = []
            if self.do_translate:
                blocks = extract_text(image)
                boxes = [block.box for block in blocks]
                texts, _ = translate_texts(
                    [block.text for block in blocks], self.target
                )
                pairs = [(block.text, text) for block, text in zip(blocks, texts)]
                image = render_translated(image, blocks, texts)
            self.signals.done.emit(image, pairs, boxes, "")
        except Exception as exc:
            self.signals.done.emit(None, [], [], str(exc))


class App:
    def __init__(self):
        self.signals = Signals()
        self.signals.done.connect(self.on_done)
        self.panel = ControlPanel()
        self.panel.request.connect(self.start)
        self.panel.show()
        self.progress = ProgressWindow()
        self.overlay = None
        self.tasks = []
        self.windows = []
        self.busy = False
        self.hotkeys = HotkeyFilter(self.on_hotkey)
        QApplication.instance().installNativeEventFilter(self.hotkeys)
        if len(self.hotkeys.ids) != len(HOTKEY_KEYS):
            self.panel.set_status("Частина гарячих клавіш зайнята іншими застосунками")
        QApplication.instance().aboutToQuit.connect(self.hotkeys.unregister)

    def on_hotkey(self, key):
        if key == "panel":
            self.start(self.panel.mode.currentData())
        else:
            self.start(key, translate=True)

    def start(self, mode, translate=None):
        if self.busy:
            return
        self.busy = True
        do_translate = (
            self.panel.do_translate.isChecked() if translate is None else translate
        )
        target = self.panel.target.currentData()
        self.panel.hide()
        self.progress.show_centered()
        if mode == "full":
            QTimer.singleShot(
                CAPTURE_DELAY_MS, lambda: self.capture(None, do_translate, target)
            )
            return
        overlay = SelectionOverlay()
        self.overlay = overlay
        ratio = overlay.devicePixelRatioF()
        overlay.selected.connect(
            lambda rect: self.on_region(rect, ratio, do_translate, target)
        )
        overlay.show()
        overlay.raise_()
        overlay.activateWindow()

    def on_region(self, rect, ratio, do_translate, target):
        overlay = self.overlay
        self.overlay = None
        if overlay is not None:
            overlay.hide()
            overlay.deleteLater()
        if rect is None:
            self.busy = False
            self.progress.hide()
            self.panel.show()
            return
        region = (
            round(rect.left() * ratio),
            round(rect.top() * ratio),
            round(rect.width() * ratio),
            round(rect.height() * ratio),
        )
        QTimer.singleShot(
            CAPTURE_DELAY_MS, lambda: self.capture(region, do_translate, target)
        )

    def capture(self, region, do_translate, target):
        task = CaptureTask(region, do_translate, target, self.signals)
        self.tasks.append(task)
        QThreadPool.globalInstance().start(task)

    def on_done(self, image, pairs, boxes, error):
        self.busy = False
        self.tasks.clear()
        self.progress.hide()
        self.panel.show()
        if error:
            QMessageBox.warning(self.panel, "Помилка", error)
            return
        if image is None:
            return
        window = ResultWindow(image, pairs, boxes)
        self.windows.append(window)
        window.copy_image()
        window.show()


if __name__ == "__main__":
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    application = QApplication(sys.argv)
    controller = App()
    sys.exit(application.exec())
