import ctypes
from ctypes import wintypes

import mss
from PIL import Image


def cursor_monitor(monitors):
    position = wintypes.POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(position))
    for monitor in monitors[1:]:
        left = monitor["left"]
        top = monitor["top"]
        if (
            left <= position.x < left + monitor["width"]
            and top <= position.y < top + monitor["height"]
        ):
            return monitor
    return monitors[1] if len(monitors) > 1 else monitors[0]


def grab_screen(region=None):
    with mss.MSS() as sct:
        if region is None:
            shot = sct.grab(cursor_monitor(sct.monitors))
        else:
            left, top, width, height = region
            shot = sct.grab({"left": left, "top": top, "width": width, "height": height})
    return Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
