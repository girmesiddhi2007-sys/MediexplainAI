"""
OCR module.

Extracts raw text from an uploaded PDF/JPG/JPEG/PNG lab report.

Design notes:
- Uses Tesseract OCR (via pytesseract) with OpenCV preprocessing for images.
- PDFs are first converted to images with pdf2image (needs poppler on Windows)
  and, if that fails, text is pulled directly from the PDF with PyPDF2
  (works for "digital" PDFs that are not scanned).
- If Tesseract / poppler are not installed on the demo machine, OCR is
  skipped and a clear, user-facing error is returned instead of crashing -
  this keeps the rest of the pipeline demoable with the bundled sample data.
"""
import io
import os
from dataclasses import dataclass
from typing import Optional

from config.settings import TESSERACT_CMD, POPPLER_PATH


@dataclass
class OCRResult:
    success: bool
    text: str = ""
    error: Optional[str] = None
    engine_used: str = ""


def _configure_tesseract():
    import pytesseract
    if TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
    return pytesseract


def _preprocess_image(pil_image):
    """Basic OpenCV preprocessing to improve OCR accuracy on scanned reports."""
    import cv2
    import numpy as np

    img = np.array(pil_image.convert("RGB"))
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    gray = cv2.bilateralFilter(gray, 9, 75, 75)
    thresh = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11
    )
    return thresh


def _ocr_image(pil_image) -> OCRResult:
    try:
        pytesseract = _configure_tesseract()
    except Exception as e:
        return OCRResult(success=False, error=f"Tesseract/pytesseract is not available: {e}")

    try:
        processed = _preprocess_image(pil_image)
    except Exception:
        processed = pil_image  # OpenCV not available - fall back to raw image

    try:
        text = pytesseract.image_to_string(processed)
        if not text or not text.strip():
            return OCRResult(success=False, error="OCR ran but no readable text was found in the image.")
        return OCRResult(success=True, text=text, engine_used="tesseract")
    except Exception as e:
        return OCRResult(success=False, error=f"OCR failed to run: {e}")


def _pdf_to_images(file_bytes: bytes):
    from pdf2image import convert_from_bytes
    kwargs = {}
    if POPPLER_PATH:
        kwargs["poppler_path"] = POPPLER_PATH
    return convert_from_bytes(file_bytes, **kwargs)


def _pdf_extract_text_directly(file_bytes: bytes) -> str:
    from PyPDF2 import PdfReader
    reader = PdfReader(io.BytesIO(file_bytes))
    chunks = []
    for page in reader.pages:
        chunks.append(page.extract_text() or "")
    return "\n".join(chunks).strip()


def extract_text(file_bytes: bytes, filename: str) -> OCRResult:
    """
    Main entry point. Returns an OCRResult with either extracted text
    or a clear error message suitable for display in the UI.
    """
    ext = os.path.splitext(filename)[1].lower().lstrip(".")

    if ext in ("jpg", "jpeg", "png"):
        try:
            from PIL import Image
            pil_image = Image.open(io.BytesIO(file_bytes))
        except Exception as e:
            return OCRResult(success=False, error=f"Could not open image file: {e}")
        return _ocr_image(pil_image)

    if ext == "pdf":
        # First try direct text extraction (fast, works for digital/text PDFs)
        try:
            direct_text = _pdf_extract_text_directly(file_bytes)
        except Exception:
            direct_text = ""

        if direct_text and len(direct_text) > 30:
            return OCRResult(success=True, text=direct_text, engine_used="pdf-text-layer")

        # Fall back to rasterizing pages and running OCR (for scanned PDFs)
        try:
            images = _pdf_to_images(file_bytes)
        except Exception as e:
            return OCRResult(
                success=False,
                error=(
                    "This PDF has no extractable text layer and could not be converted to "
                    f"images for OCR (poppler may be missing): {e}"
                ),
            )

        all_text = []
        for img in images:
            result = _ocr_image(img)
            if result.success:
                all_text.append(result.text)
        combined = "\n".join(all_text).strip()
        if not combined:
            return OCRResult(success=False, error="OCR could not read any text from the PDF pages.")
        return OCRResult(success=True, text=combined, engine_used="tesseract-on-pdf-pages")

    return OCRResult(success=False, error=f"Unsupported file type: .{ext}")
