from __future__ import annotations

from pathlib import Path
from typing import Iterable, Iterator, Tuple

SUPPORTED_EXTS = {
    ".jpg",
    ".jpeg",
    ".jpe",
    ".tif",
    ".tiff",
    ".cr2",
    ".cr3",
    ".nef",
    ".arw",
    ".dng",
    ".raf",
    ".orf",
    ".rw2",
    ".pef",
    ".srw",
    ".sr2",
}


def is_supported_image(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in SUPPORTED_EXTS


def iter_input_files(paths: Iterable[Path]) -> Iterator[Tuple[Path, Path]]:
    """
    Yield (file_path, root) where root is used to compute relative output path.
    For a directory input, root is the directory itself. For a file input, root is its parent.
    """
    for p in paths:
        if p.is_dir():
            root = p
            for file_path in p.rglob("*"):
                if is_supported_image(file_path):
                    yield file_path, root
        elif is_supported_image(p):
            yield p, p.parent


def make_output_paths(
    file_path: Path, root: Path, out_dir: Path
) -> tuple[Path, Path, Path]:
    rel = file_path.relative_to(root)
    out_subdir = out_dir / rel.parent
    stem = file_path.stem
    thumb_path = out_subdir / f"{stem}__thumb.jpg"
    exif_path = out_subdir / f"{stem}__exif.json"
    return out_subdir, thumb_path, exif_path
