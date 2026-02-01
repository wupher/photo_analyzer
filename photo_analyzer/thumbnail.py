from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

try:
    import rawpy  # type: ignore
except Exception:  # pragma: no cover
    rawpy = None


def _save_thumbnail(img: Image.Image, out_path: Path, size: int, quality: int) -> None:
    img = ImageOps.exif_transpose(img)
    img = img.convert("RGB")
    img.thumbnail((size, size))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="JPEG", quality=quality, optimize=True)


def create_thumbnail(
    path: Path, out_path: Path, size: int, quality: int
) -> tuple[bool, str | None]:
    ext = path.suffix.lower()
    if ext in {".jpg", ".jpeg", ".jpe", ".tif", ".tiff"}:
        try:
            with Image.open(path) as img:
                _save_thumbnail(img, out_path, size, quality)
            return True, None
        except Exception as exc:
            return False, f"Failed to thumbnail image: {exc}"

    if rawpy is None:
        return False, "rawpy not installed; RAW thumbnail skipped."

    try:
        with rawpy.imread(str(path)) as raw:
            try:
                thumb = raw.extract_thumb()
                if thumb.format == rawpy.ThumbFormat.JPEG:
                    img = Image.open(BytesIO(thumb.data))
                    _save_thumbnail(img, out_path, size, quality)
                    return True, None
                if thumb.format == rawpy.ThumbFormat.BITMAP:
                    img = Image.fromarray(thumb.data)
                    _save_thumbnail(img, out_path, size, quality)
                    return True, None
            except Exception:
                pass

            rgb = raw.postprocess(use_camera_wb=True, no_auto_bright=True)
            img = Image.fromarray(rgb)
            _save_thumbnail(img, out_path, size, quality)
            return True, None
    except Exception as exc:
        return False, f"RAW processing failed: {exc}"
