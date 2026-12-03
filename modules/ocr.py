"""
OCR module.

Extracts raw text from an uploaded PDF/JPG/JPEG/PNG lab report.

Design notes:
- Uses Tesseract OCR (via pytesseract) with optional OpenCV preprocessing for images.
- PDFs first try direct text extraction via PyPDF2 (works for "digital" PDFs
  and runs anywhere including Vercel serverless without native binaries).
- If direct text extraction finds no text layer, PDFs fall back to pdf2image +
  Tesseract (needs poppler + tesseract installed locally).
- On serverless hosts without Tesseract, if ANTHROPIC_API_KEY is configured and
  FORCE_OFFLINE_DEMO is false, images fall back to Claude Vision transcription;
  otherwise a clear user-facing flag (`needs_client_ocr`) lets the web UI run
  in-browser OCR or prompt the user cleanly instead of crashing.
"""
import base64
import io
import os
from dataclasses import dataclass
from typing import Optional

from config.settings import TESSERACT_CMD, POPPLER_PATH, ANTHROPIC_API_KEY, FORCE_OFFLINE_DEMO


@dataclass
class OCRResult:
    success: bool
    text: str = ""
    error: Optional[str] = None
    engine_used: str = ""
    needs_client_ocr: bool = False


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


def _ocr_image_with_vision(file_bytes: bytes, ext: str) -> Optional[OCRResult]:
    """Serverless fallback using Anthropic Vision when Tesseract binary is absent."""
    if not ANTHROPIC_API_KEY or FORCE_OFFLINE_DEMO:
        return None
    media_types = {
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "png": "image/png",
    }
    media_type = media_types.get(ext.lower())
    if not media_type:
        return None

    try:
        import anthropic

        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        b64 = base64.standard_b64encode(file_bytes).decode("ascii")
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1500,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": b64,
                            },
                        },
                        {
                            "type": "text",
                            "text": (
                                "Transcribe the laboratory report text from this image accurately, "
                                "one test row per line with test name, numeric value, unit, and "
                                "reference range separated by spaces. Output only the extracted text "
                                "without commentary or interpretation."
                            ),
                        },
                    ],
                }
            ],
        )
        parts = [block.text for block in response.content if getattr(block, "type", "") == "text"]
        text = "\n".join(parts).strip()
        if text:
            return OCRResult(success=True, text=text, engine_used="claude-vision-ocr")
    except Exception:
        return None
    return None


def _ocr_image(pil_image, file_bytes: Optional[bytes] = None, ext: str = "") -> OCRResult:
    try:
        pytesseract = _configure_tesseract()
    except Exception as e:
        if file_bytes:
            vision = _ocr_image_with_vision(file_bytes, ext)
            if vision:
                return vision
        return OCRResult(
            success=False,
            error=f"Tesseract/pytesseract is not available on the server: {e}",
            needs_client_ocr=True,
        )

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
        if file_bytes:
            vision = _ocr_image_with_vision(file_bytes, ext)
            if vision:
                return vision
        return OCRResult(
            success=False,
            error=f"Server OCR is unavailable ({e}).",
            needs_client_ocr=True,
        )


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
        return _ocr_image(pil_image, file_bytes=file_bytes, ext=ext)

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
                    f"images for OCR on the server ({e}). Try uploading a page photo (JPG/PNG) "
                    "or pasting the report text directly."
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
