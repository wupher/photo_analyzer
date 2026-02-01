# photo_analyzer

CLI tool that generates JPEG thumbnails and EXIF metadata JSON for photos (JPEG and common RAW formats).

## Install (uv)

```bash
uv python install 3.14
uv sync
```

Optional RAW preview support (recommended when you need previews from RAW files):

```bash
uv sync --extra raw
```

## Usage

Analyze a single file:

```bash
uv run photo-analyzer /path/to/photo.jpg
```

Analyze a directory recursively:

```bash
uv run photo-analyzer /path/to/photos --out ./output
```

Flags:

- `--out DIR` output directory (default `./output`)
- `--thumb-size INT` long edge in pixels (default `512`)
- `--thumb-quality INT` JPEG quality (default `85`)
- `--include-raw-tags/--no-include-raw-tags` include raw tag dump (default `true`)
- `--overwrite` overwrite existing outputs (default `false`)
- `--clipboard` copy generated files to macOS clipboard
- `--verbose`

## Output layout

For each input image `<name>.<ext>`:

- `<output_dir>/<relative_path>/<name>__thumb.jpg`
- `<output_dir>/<relative_path>/<name>__exif.json`

The relative path mirrors the input folder structure.

## EXIF JSON

The JSON has two top-level keys:

- `summary`: human-friendly fields (camera, exposure, capture time, etc.)
- `raw`: original tag/value mapping when available

Warnings are derived from EXIF values only (e.g., high ISO or slow shutter).

## RAW support caveats

- RAW processing is best-effort.
- If `rawpy` is installed, the tool will try to use the embedded thumbnail, or render a small preview.
- If RAW preview fails, the tool still emits EXIF JSON and prints a warning.

## Tests

```bash
uv run pytest
```
