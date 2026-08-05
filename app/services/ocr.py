from dataclasses import dataclass
from time import perf_counter

import cv2
import numpy as np
import pytesseract

from app.core.config import settings


@dataclass(slots=True)
class OCRResult:
    text: str
    language: str
    processing_ms: float


def decode_image(content: bytes) -> np.ndarray:
    buffer = np.frombuffer(content, dtype=np.uint8)
    image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Không thể đọc định dạng ảnh đã tải lên.")
    return image


def preprocess(image: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (3, 3), 0)
    return cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]


def recognize(content: bytes, language: str) -> OCRResult:
    if settings.tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd

    started = perf_counter()
    image = preprocess(decode_image(content))
    text = pytesseract.image_to_string(image, lang=language).strip()
    elapsed_ms = (perf_counter() - started) * 1000
    return OCRResult(text=text, language=language, processing_ms=round(elapsed_ms, 2))
