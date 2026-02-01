from __future__ import annotations

from pathlib import Path
from typing import Any

import exifread
from PIL import Image

ORIENTATION_MAP = {
    1: "Horizontal (normal)",
    2: "Mirrored horizontal",
    3: "Rotated 180",
    4: "Mirrored vertical",
    5: "Mirrored horizontal then rotated 90 CCW",
    6: "Rotated 90 CW",
    7: "Mirrored horizontal then rotated 90 CW",
    8: "Rotated 90 CCW",
}


def read_raw_tags(path: Path, include_raw_tags: bool) -> dict[str, str]:
    if not include_raw_tags:
        return {}
    try:
        with path.open("rb") as f:
            tags = exifread.process_file(f, details=False)
        return {str(k): str(v) for k, v in tags.items()}
    except Exception:
        return {}


def read_basic_info(path: Path) -> dict[str, Any]:
    info: dict[str, Any] = {
        "path": str(path),
        "size_bytes": path.stat().st_size,
        "format": None,
        "width": None,
        "height": None,
        "orientation": None,
    }
    try:
        with Image.open(path) as img:
            info["format"] = img.format
            info["width"], info["height"] = img.size
            try:
                exif = img.getexif()
                orientation = exif.get(274)
                if orientation is not None:
                    info["orientation"] = ORIENTATION_MAP.get(orientation, str(orientation))
            except Exception:
                pass
    except Exception:
        pass
    return info
