from dataclasses import dataclass

import numpy as np
from PIL import Image

_ENGINE = None


@dataclass
class TextBlock:
    box: tuple[int, int, int, int]
    text: str
    score: float


def _get_engine():
    global _ENGINE
    if _ENGINE is None:
        from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR

        _ENGINE = RapidOCR(
            params={
                "Rec.lang_type": LangRec.ESLAV,
                "Rec.ocr_version": OCRVersion.PPOCRV5,
                "Rec.model_type": ModelType.MOBILE,
            }
        )
    return _ENGINE


def extract_text(image: Image.Image) -> list[TextBlock]:
    result = _get_engine()(np.asarray(image.convert("RGB")))
    blocks = []
    for points, text, score in zip(result.boxes, result.txts, result.scores):
        text = str(text).strip()
        if not text:
            continue
        xs = [float(point[0]) for point in points]
        ys = [float(point[1]) for point in points]
        box = (int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys)))
        blocks.append(TextBlock(box, text, float(score)))
    return blocks
