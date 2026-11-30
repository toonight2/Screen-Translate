from pathlib import Path

APP_NAME = "Screen Translate"
HOTKEY_CAPTURE = "ctrl+shift+s"
HOTKEY_FULL = "ctrl+shift+f"
HOTKEY_REGION = "ctrl+shift+r"
CAPTURE_DELAY_MS = 350
LANG_CODES = {"uk": "ukrainian", "en": "english"}
TARGET_LABELS = {"auto": "Авто", "uk": "Українська", "en": "English"}
FONT_PATHS = (
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/consola.ttf",
)
TEXT_BG = (255, 255, 255, 235)
TEXT_FG = (16, 18, 24, 255)
OUTPUT_DIR = Path.home() / "Pictures" / "Screen Translate"
