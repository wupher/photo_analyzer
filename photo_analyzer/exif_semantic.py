from __future__ import annotations

from datetime import datetime
from fractions import Fraction
from typing import Any


def _get_tag(raw: dict[str, str], *keys: str) -> str | None:
    for k in keys:
        v = raw.get(k)
        if v is not None:
            return v
    return None


def _ratio_to_float(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        if "/" in value:
            num, den = value.split("/", 1)
            return float(Fraction(int(num.strip()), int(den.strip())))
        return float(value)
    except Exception:
        return None


def _format_shutter(seconds: float | None) -> str | None:
    if seconds is None:
        return None
    if seconds >= 1:
        if seconds.is_integer():
            return f"{int(seconds)}s"
        return f"{seconds:.2f}s"
    try:
        frac = Fraction(seconds).limit_denominator(8000)
        return f"{frac.numerator}/{frac.denominator}"
    except Exception:
        return f"{seconds:.4f}s"


def _parse_datetime(value: str | None) -> str | None:
    if not value:
        return None
    try:
        dt = datetime.strptime(value, "%Y:%m:%d %H:%M:%S")
        return dt.strftime("%Y-%m-%dT%H:%M:%S")
    except Exception:
        return value


def _parse_gps_coord(raw_value: str | None, ref: str | None) -> float | None:
    if raw_value is None or ref is None:
        return None
    try:
        parts = [p.strip() for p in raw_value.strip("[]").split(",")]
        nums = []
        for p in parts:
            if "/" in p:
                n, d = p.split("/", 1)
                nums.append(float(Fraction(int(n), int(d))))
            else:
                nums.append(float(p))
        if len(nums) < 3:
            return None
        deg, minutes, seconds = nums[:3]
        coord = deg + minutes / 60.0 + seconds / 3600.0
        if ref.upper() in {"S", "W"}:
            coord = -coord
        return coord
    except Exception:
        return None


def build_summary(
    basic_info: dict[str, Any], raw: dict[str, str]
) -> dict[str, Any]:
    summary: dict[str, Any] = {
        "file": {
            "path": basic_info.get("path"),
            "size_bytes": basic_info.get("size_bytes"),
            "mime_or_format": basic_info.get("format"),
            "width": basic_info.get("width"),
            "height": basic_info.get("height"),
            "orientation": basic_info.get("orientation"),
        },
        "camera": {
            "make": _get_tag(raw, "Image Make"),
            "model": _get_tag(raw, "Image Model"),
            "lens_model": _get_tag(raw, "EXIF LensModel", "EXIF LensSpecification"),
        },
        "capture": {
            "datetime_original": _parse_datetime(
                _get_tag(raw, "EXIF DateTimeOriginal", "Image DateTime")
            ),
            "timezone": _get_tag(
                raw,
                "EXIF OffsetTimeOriginal",
                "EXIF OffsetTime",
                "EXIF OffsetTimeDigitized",
            ),
            "gps": None,
        },
        "exposure": {
            "shutter_seconds": None,
            "shutter_str": None,
            "aperture_fnumber": _ratio_to_float(_get_tag(raw, "EXIF FNumber")),
            "iso": _ratio_to_float(_get_tag(raw, "EXIF ISOSpeedRatings")),
            "exposure_compensation": _ratio_to_float(
                _get_tag(raw, "EXIF ExposureBiasValue")
            ),
            "exposure_mode": _get_tag(raw, "EXIF ExposureMode"),
            "metering_mode": _get_tag(raw, "EXIF MeteringMode"),
        },
        "focus": {
            "focal_length_mm": _ratio_to_float(_get_tag(raw, "EXIF FocalLength")),
            "focal_length_35mm_equiv": _ratio_to_float(
                _get_tag(raw, "EXIF FocalLengthIn35mmFilm")
            ),
            "focus_mode": _get_tag(
                raw,
                "EXIF FocusMode",
                "MakerNote FocusMode",
                "MakerNote:FocusMode",
            ),
        },
        "light": {
            "white_balance": _get_tag(raw, "EXIF WhiteBalance"),
            "flash": _get_tag(raw, "EXIF Flash"),
            "color_space": _get_tag(raw, "EXIF ColorSpace"),
        },
        "software": {
            "software": _get_tag(raw, "Image Software"),
            "firmware": _get_tag(raw, "EXIF FirmwareVersion", "Image Firmware"),
        },
        "warnings": [],
    }

    shutter = _ratio_to_float(_get_tag(raw, "EXIF ExposureTime"))
    summary["exposure"]["shutter_seconds"] = shutter
    summary["exposure"]["shutter_str"] = _format_shutter(shutter)

    lat = _parse_gps_coord(
        _get_tag(raw, "GPS GPSLatitude"), _get_tag(raw, "GPS GPSLatitudeRef")
    )
    lon = _parse_gps_coord(
        _get_tag(raw, "GPS GPSLongitude"), _get_tag(raw, "GPS GPSLongitudeRef")
    )
    alt = _ratio_to_float(_get_tag(raw, "GPS GPSAltitude"))
    if lat is not None and lon is not None:
        summary["capture"]["gps"] = {
            "lat": lat,
            "lon": lon,
            "alt": alt,
        }

    warnings: list[str] = []
    iso = summary["exposure"]["iso"]
    if iso is not None and iso >= 3200:
        warnings.append("High ISO (>=3200) may introduce noise.")
    if shutter is not None and shutter <= (1 / 30):
        warnings.append("Slow shutter (<=1/30s) may cause motion blur.")
    aperture = summary["exposure"]["aperture_fnumber"]
    if aperture is not None and aperture <= 2.0:
        warnings.append("Wide aperture (<=f/2.0) yields shallow depth of field.")

    summary["warnings"] = warnings
    return summary
