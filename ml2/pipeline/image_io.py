"""Shared Image Decoding, Normalisation, and Letterbox Preprocessing (Stage A).

Provides a single shared implementation for both backend API and offline batch evaluation.
Handles:
- Safe image decoding across WebP, AVIF, JPEG, PNG
- EXIF orientation normalisation (upright orientation)
- Alpha channel compositing over neutral roadway gray (114, 114, 114)
- Grayscale (L-mode) and 16-bit uint16 conversion to 3-channel BGR
- Exact letterbox aspect-ratio preserving padding to 640x640 canvas
- Mathematical inversion of bounding box coordinates back to original image space
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import List, Tuple

import cv2
import numpy as np
from PIL import Image, ImageOps


def decode_image_bytes(contents: bytes) -> np.ndarray:
    """Decode raw image bytes into a 3-channel uint8 BGR array respecting EXIF orientation."""
    try:
        pil_img = Image.open(io.BytesIO(contents))
        pil_img = ImageOps.exif_transpose(pil_img)

        # Handle alpha channel cleanly by compositing over neutral gray
        if pil_img.mode in ("RGBA", "LA") or (pil_img.mode == "P" and "transparency" in pil_img.info):
            bg = Image.new("RGB", pil_img.size, (114, 114, 114))
            rgba = pil_img.convert("RGBA")
            bg.paste(rgba, mask=rgba.split()[3])
            pil_img = bg
        elif pil_img.mode != "RGB":
            pil_img = pil_img.convert("RGB")

        img_np = np.array(pil_img)
        return cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
    except Exception:
        # Fallback to OpenCV native decode
        nparr = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Invalid, corrupted, or unsupported image format.")
        return img


def decode_image_file(path: str | Path) -> np.ndarray:
    """Load and decode an image from disk with EXIF orientation correction."""
    path_str = str(path)
    with open(path_str, "rb") as f:
        return decode_image_bytes(f.read())


def letterbox_image(
    img: np.ndarray, target_size: Tuple[int, int] = (640, 640)
) -> Tuple[np.ndarray, float, Tuple[int, int]]:
    """Resize image to target_size with aspect ratio preservation and neutral gray padding."""
    h, w = img.shape[:2]
    th, tw = target_size
    scale = min(th / h, tw / w)
    nh, nw = int(round(h * scale)), int(round(w * scale))
    pad_w = (tw - nw) // 2
    pad_h = (th - nh) // 2

    resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    canvas = np.full((th, tw, 3), 114, dtype=np.uint8)
    canvas[pad_h : pad_h + nh, pad_w : pad_w + nw] = resized
    return canvas, scale, (pad_w, pad_h)


def invert_box_coordinates(
    box: List[float], scale: float, pad_w: int, pad_h: int, orig_w: int, orig_h: int
) -> List[float]:
    """Map a [x1, y1, x2, y2] bounding box from letterbox canvas back to original image space."""
    x1, y1, x2, y2 = box
    x1_orig = max(0.0, min(float(orig_w), (x1 - pad_w) / scale))
    y1_orig = max(0.0, min(float(orig_h), (y1 - pad_h) / scale))
    x2_orig = max(0.0, min(float(orig_w), (x2 - pad_w) / scale))
    y2_orig = max(0.0, min(float(orig_h), (y2 - pad_h) / scale))
    return [x1_orig, y1_orig, x2_orig, y2_orig]
