"""PaddleOCR-backed searchable PDF writer for scanned Scribd pages."""

# SPDX-License-Identifier: AGPL-3.0-or-later

from __future__ import annotations

import json
import importlib
import os
import tempfile
from pathlib import Path
from typing import Any


_OCR_ENGINE = None
FONT_NAME = "NotoSansCJKkr"


def _configure_paddlex_cache() -> None:
    """Use an ASCII-only cache path for Paddle's Windows native inference API."""
    if os.name != "nt":
        return

    configured_cache = os.environ.get("PADDLE_PDX_CACHE_HOME")
    if configured_cache:
        normalized_cache = os.path.abspath(configured_cache)
        if normalized_cache.isascii():
            os.environ["PADDLE_PDX_CACHE_HOME"] = normalized_cache
            return
    elif str(Path.home()).isascii():
        return

    public_root = os.environ.get("PUBLIC", "")
    if not public_root or not public_root.isascii():
        system_drive = os.environ.get("SystemDrive", "C:")
        public_root = os.path.join(system_drive, "Users", "Public")

    windows_root = os.environ.get("WINDIR", r"C:\Windows")
    cache_candidates = (
        Path(public_root) / "Documents" / "GUI-Scribdl-py" / "PaddleX",
        Path(windows_root) / "Temp" / "GUI-Scribdl-py" / "PaddleX",
    )
    for cache_path in cache_candidates:
        if not str(cache_path).isascii():
            continue
        try:
            cache_path.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=cache_path, prefix=".write-check-"):
                pass
        except OSError:
            continue
        os.environ["PADDLE_PDX_CACHE_HOME"] = str(cache_path)
        return

    raise RuntimeError(
        "OCR needs a writable ASCII-only model cache folder on Windows. "
        "Set PADDLE_PDX_CACHE_HOME to an ASCII-only path and restart the app."
    )


def _get_ocr_engine():
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        _configure_paddlex_cache()
        PaddleOCR = importlib.import_module("paddleocr").PaddleOCR

        _OCR_ENGINE = PaddleOCR(
            text_detection_model_name="PP-OCRv5_mobile_det",
            text_recognition_model_name="korean_PP-OCRv5_mobile_rec",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            device="cpu",
        )
    return _OCR_ENGINE


def _plain_list(value: Any) -> list:
    if value is None:
        return []
    if hasattr(value, "tolist"):
        return value.tolist()
    return list(value)


def _result_data(result: Any) -> dict:
    payload = getattr(result, "json", None)
    if callable(payload):
        payload = payload()
    if payload is None:
        payload = result
    if isinstance(payload, str):
        payload = json.loads(payload)
    if not isinstance(payload, dict):
        try:
            payload = dict(payload)
        except (TypeError, ValueError):
            return {}
    if isinstance(payload.get("res"), dict):
        payload = payload["res"]
    return payload


def _boxes(data: dict) -> list:
    polygons = _plain_list(data.get("rec_polys"))
    if polygons:
        return polygons
    boxes = _plain_list(data.get("rec_boxes"))
    return [
        [[box[0], box[1]], [box[2], box[1]], [box[2], box[3]], [box[0], box[3]]]
        for box in boxes
        if len(box) >= 4
    ]


def _draw_text_layer(page, data: dict, scale_x: float, scale_y: float, font_path: Path) -> None:
    texts = _plain_list(data.get("rec_texts"))
    polygons = _boxes(data)
    for text, polygon in zip(texts, polygons):
        text = str(text).strip().replace("\r", " ").replace("\n", " ")
        if not text or not polygon:
            continue
        points = [[float(point[0]), float(point[1])] for point in polygon if len(point) >= 2]
        if not points:
            continue

        left = min(point[0] for point in points) * scale_x
        top = min(point[1] for point in points) * scale_y
        bottom = max(point[1] for point in points) * scale_y
        box_height = max(1.0, bottom - top)
        font_size = min(30.0, max(4.0, box_height * 0.78))
        baseline = top + min(box_height * 0.88, font_size)
        page.insert_text(
            (max(0.0, left), max(font_size, baseline)),
            text,
            fontname=FONT_NAME,
            fontfile=str(font_path),
            fontsize=font_size,
            render_mode=3,
            color=(0, 0, 0),
            overlay=True,
        )


def write_searchable_pdf(
    image_paths: list[str],
    output_path: str,
    title: str,
    *,
    progress_callback=None,
    cancel_event=None,
) -> bool:
    """Create an image-preserving PDF with a hidden Korean OCR text layer."""
    from PIL import Image
    pymupdf = importlib.import_module("pymupdf")

    if not image_paths:
        raise ValueError("OCR에 전달할 페이지 이미지가 없습니다.")

    module_dir = Path(__file__).resolve().parent
    font_path = module_dir / "assets" / "fonts" / "NotoSansCJKkr-Regular.ttf"
    if not font_path.is_file():
        raise FileNotFoundError(f"OCR PDF 글꼴을 찾을 수 없습니다: {font_path}")
    if progress_callback:
        progress_callback("ocr_model", 0, len(image_paths))
    ocr = _get_ocr_engine()

    destination = Path(output_path)
    temporary_output = destination.with_name(destination.stem + ".ocr-temp.pdf")
    document = pymupdf.open()
    document.set_metadata({"title": title, "author": "GUI Scribdl-py"})

    try:
        for page_index, image_path in enumerate(image_paths, start=1):
            if cancel_event is not None and cancel_event.is_set():
                raise InterruptedError("OCR 작업이 사용자 요청으로 중단되었습니다.")

            with Image.open(image_path) as image:
                image_width, image_height = image.size
            # Keep a fixed scale so image pixels and OCR coordinates map exactly.
            page_width = image_width * 0.75
            page_height = image_height * 0.75
            scale_x = page_width / image_width
            scale_y = page_height / image_height
            page = document.new_page(width=page_width, height=page_height)
            page.insert_image(page.rect, filename=str(image_path))

            results = ocr.predict(str(image_path))
            for result in results:
                data = _result_data(result)
                _draw_text_layer(page, data, scale_x, scale_y, font_path)

            if progress_callback:
                progress_callback("ocr", page_index, len(image_paths))

        if cancel_event is not None and cancel_event.is_set():
            raise InterruptedError("OCR 작업이 사용자 요청으로 중단되었습니다.")
        document.save(str(temporary_output), garbage=4, deflate=True)
        document.close()
        os.replace(temporary_output, destination)
        return True
    except InterruptedError:
        try:
            document.close()
        except Exception:
            pass
        temporary_output.unlink(missing_ok=True)
        return False
    except Exception:
        try:
            document.close()
        except Exception:
            pass
        temporary_output.unlink(missing_ok=True)
        raise
