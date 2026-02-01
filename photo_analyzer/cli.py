from __future__ import annotations

import argparse
import json
import sys
import subprocess
from urllib.parse import quote
from pathlib import Path

from .exif_reader import read_basic_info, read_raw_tags
from .exif_semantic import build_summary
from .io_utils import iter_input_files
from .thumbnail import create_thumbnail


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="photo-analyzer")
    parser.add_argument("paths", nargs="*", help="Input file(s) or directory(ies)")
    parser.add_argument("--out", default="./output", help="Output directory")
    parser.add_argument("--thumb-size", type=int, default=512, help="Thumbnail long edge")
    parser.add_argument(
        "--thumb-quality", type=int, default=85, help="Thumbnail JPEG quality"
    )
    parser.add_argument(
        "--include-raw-tags",
        default=True,
        action=argparse.BooleanOptionalAction,
        help="Include raw EXIF tag dump",
    )
    parser.add_argument(
        "--overwrite", action="store_true", help="Overwrite existing outputs"
    )
    parser.add_argument(
        "--clipboard",
        action="store_true",
        help="Copy generated files to macOS clipboard",
    )
    parser.add_argument("--verbose", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if not args.paths:
        print("No input paths provided. Use --help for usage.", file=sys.stderr)
        return 2

    out_dir = Path(args.out)
    paths = [Path(p) for p in args.paths]
    clipboard_files: list[Path] = []

    any_found = False
    for in_path in paths:
        if not in_path.exists():
            print(f"Warning: input path not found: {in_path}", file=sys.stderr)

    for file_path, root in iter_input_files(paths):
        any_found = True
        rel = file_path.relative_to(root)
        out_subdir = out_dir / rel.parent
        stem = file_path.stem
        thumb_path = out_subdir / f"{stem}__thumb.jpg"
        exif_path = out_subdir / f"{stem}__exif.json"

        if not args.overwrite and thumb_path.exists() and exif_path.exists():
            if args.verbose:
                print(f"Skip (exists): {file_path}")
            continue

        try:
            raw = read_raw_tags(file_path, args.include_raw_tags)
            basic = read_basic_info(file_path)
            summary = build_summary(basic, raw)
            _write_json(exif_path, {"summary": summary, "raw": raw})
        except Exception as exc:
            print(f"Error reading EXIF for {file_path}: {exc}", file=sys.stderr)

        ok, warning = create_thumbnail(
            file_path, thumb_path, args.thumb_size, args.thumb_quality
        )
        if warning:
            print(f"Warning: {file_path}: {warning}", file=sys.stderr)
        if args.verbose and ok:
            print(f"Wrote: {thumb_path}")
            print(f"Wrote: {exif_path}")

        if args.clipboard:
            if thumb_path.exists():
                clipboard_files.append(thumb_path)
            if exif_path.exists():
                clipboard_files.append(exif_path)

    if not any_found:
        print("No supported images found.", file=sys.stderr)
        return 1

    if args.clipboard:
        if sys.platform != "darwin":
            print("Warning: --clipboard is only supported on macOS.", file=sys.stderr)
        elif clipboard_files:
            _copy_files_to_macos_clipboard(clipboard_files)
        else:
            print("Warning: no files to copy to clipboard.", file=sys.stderr)
    return 0


def _copy_files_to_macos_clipboard(paths: list[Path]) -> None:
    try:
        posix_paths = [p.resolve().as_posix() for p in paths]
        js_array = ", ".join([f'"{p}"' for p in posix_paths])
        script = f"""
            ObjC.import('AppKit');
            ObjC.import('Foundation');
            var pb = $.NSPasteboard.generalPasteboard;
            pb.clearContents;
            var items = $.NSMutableArray.alloc.init;
            var paths = [{js_array}];
            for (var i = 0; i < paths.length; i++) {{
              var url = $.NSURL.fileURLWithPath(paths[i]);
              items.addObject(url);
            }}
            pb.writeObjects(items);
            // Also write legacy filenames type for broader app compatibility.
            var filenamesArray = $.NSArray.arrayWithArray(paths);
            pb.setPropertyListForType(filenamesArray, $.NSFilenamesPboardType);
        """
        subprocess.run(["/usr/bin/osascript", "-l", "JavaScript", "-e", script], check=True)
    except Exception as exc:
        print(f"Warning: failed to copy to clipboard: {exc}", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
