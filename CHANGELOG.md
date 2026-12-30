# Changelog

All notable changes to **BioPanel Studio** (formerly *BioFigure Studio*) will be documented in this file.

## [v2.1.3] - 2026-12-30

### Changed
- **Project rebranded to BioPanel Studio** (`AlanChang-2002/BioPanel_Studio`, Python package `biopanel_studio`, CLI `biopanel-studio`, project files `.bpproj`) to avoid naming conflicts with unrelated apps.
- **Seamless backward compatibility**: Existing `~/.biofigure_studio_memory.json` libraries are automatically migrated to `~/.biopanel_studio_memory.json` on first launch, and project import continues to support legacy `.bfproj` and `.json` files alongside `.bpproj`.

## [v2.1.2] - 2026-12-30

### Fixed
- **Cross-platform Redo shortcuts (`Ctrl+Y` / `Ctrl+Shift+Z` / `Cmd+Shift+Z`)**: Deduplicated `QKeySequence.keyBindings(StandardKey.Redo)` against explicit `Ctrl+Shift+Z` and `Ctrl+Y` bindings so Windows and Linux no longer hit ambiguous shortcut conflicts on `Ctrl+Y` and also support `Ctrl+Shift+Z`.
- **Safe `.bfproj` export error handling**: Wrapped `_export_project_file()` in `try/except` with a clear error dialog instead of aborting when exporting to an unwritable, read-only, or disconnected path.
- **Verified SVG export error handling**: Exported SVG now renders through a memory buffer, checks `QPainter.begin()`/`end()` and non-empty output, and reports write errors via an error dialog instead of silently claiming success.
- **Lossless same-project multi-window conflict preservation**: Upgraded disk change detection with SHA-256 content hashing and 3-way conflict detection; when two open windows concurrently edit the same project, both versions are preserved automatically (creating a `(Conflict Copy)` for the second window's edits) with a clear user notification.
- **`.bfproj` archive safety limits**: Enforced file count (`256`), `project.json` size (`16 MB`), and total uncompressed asset extraction (`512 MB`) limits during `.bfproj` import to guard against malformed/zip-bomb archives.

### Improved
- **Natural filename sorting for multi-file image placement**: Multi-selected or dropped images (`img1`, `img2`, …, `img10`) now fill grid slots in natural numerical order instead of lexicographical OS order.
- **Resilient auto-save & close handling**: Auto-save and window close gracefully handle read-only/unwritable storage without crashing.

## [v2.1.1] - 2026-12-30

### Fixed
- **Prevent malformed `.bfproj` imports from bricking startup**: `import_project()` now strictly validates JSON structure and required fields (including non-empty `name`) before mutating or saving project memory, with automatic rollback on save failure and resilient recovery in `ProjectStore._load()`.
- **Automatic backup of corrupted memory files**: When `~/.biofigure_studio_memory.json` is damaged, BioFigure Studio now preserves a timestamped `.corrupt.<timestamp>.bak` copy before resetting and alerts the user.
- **Safe concurrent multi-window saves**: Added cross-platform advisory file locking, unique atomic temporary files, and disk merge-on-save so multiple open windows never overwrite each other's newly created or modified projects.
- **True 300 DPI PNG metadata**: Exported PNGs now embed `300 DPI` (`11811 px/m`) in the PNG `pHYs` chunk instead of defaulting to 96 DPI.
- **EXIF auto-orientation & large/CMYK/16-bit image support**: Unified `QImageReader` loading with `setAutoTransform(True)`, unlimited allocation limit (`setAllocationLimit(0)`), and CMYK-to-ARGB32 normalization across canvas preview, PNG/SVG, PPTX, and Office clipboard exports.
- **Broken or missing image detection**: Slots with moved/deleted or corrupted images now render a clear red warning indicator on the canvas and trigger a confirmation dialog before exporting PPTX, PNG, SVG, Office Clipboard, or `.bfproj`.
- **Drag-and-drop boundary & overflow handling**: Dropping files outside a grid slot is cleanly ignored instead of overwriting slot (0,0); excess or corrupted files now trigger clear warnings instead of being silently dropped.
- **Long label fitting**: Long column headers, rotated channel labels, and axis labels automatically wrap and scale to fit without clipping in canvas, PNG, SVG, and PPTX (`wrap="square"` + `normAutofit`).
- **Quadrant percentage validation**: Flow Cytometry quadrant editor now validates numeric percentages within `0–100%`, auto-normalizes `%` suffixes, rejects invalid text/out-of-range values, and warns if the quadrant sum exceeds `100%`.

### Added
- **Portable `.bfproj` bundles**: Exporting a project now creates a self-contained `.bfproj` archive embedding all referenced images (while staying backward-compatible with legacy JSON `.bfproj` files and warning if any legacy paths are missing on import).
- **Undo / Redo (`Ctrl+Z` / `Cmd+Z`, `Ctrl+Shift+Z` / `Ctrl+Y`)**: Per-project undo/redo history with Edit menu entries and toolbar buttons, covering image clears, preset changes, drag-swaps, deletions, and layout/label edits.
- **Data-loss confirmations**: Added confirmation before **Clear Images**, and a **Keep Custom Labels / Reset to Preset Defaults / Cancel** prompt when switching presets after customizing labels, colors, or quadrant values.
- **Improved canvas controls**: Single left-click selects a slot without popping up the file picker; double-click picks/replaces images; drag-and-drop between slots swaps images (and Flow quadrant values); `Delete`/`Backspace` removes the selected slot's image; arrow keys navigate slots.

## [v2.1.0] - 2026-12-26

### Added
- **Multi-language support (i18n)** via `biofigure_studio/i18n.py` supporting 5 languages:
  - English (`en`)
  - Traditional Chinese / 繁體中文 (`zh_TW`)
  - Simplified Chinese / 简体中文 (`zh_CN`)
  - Japanese / 日本語 (`ja`)
  - Korean / 한국어 (`ko`)
- **Top-left live language selector (`🌐`)** in the main toolbar that switches all UI controls, canvas placeholders, dialogs, context menus, and status messages instantaneously without restarting.
- Persistent language preference saved in `~/.biofigure_studio_memory.json` with OS locale auto-detection on first launch.
- Open-source GitHub repository packaging (`README.md`, `README.zh-TW.md`, `README.zh-CN.md`, `README.ja.md`, `README.ko.md`, `CONTRIBUTING.md`, `LICENSE`, `pyproject.toml`, `requirements.txt`, `.gitignore`) and automated GitHub Actions release builds for Windows `.exe` and macOS `.app`.

### Improved
- Refined sidebar action button layout and inspector spacing so all 5 languages display cleanly without text clipping.
- Expanded cross-platform CJK/Latin font fallback stack in the Qt stylesheet.
- Added injectable `memory_path` argument to `MainWindow` and `ProjectStore` for isolated automated testing.

## [v2.0.0] - 2026-12-24

### Added
- Native PyQt6 rewrite with instant launch architecture (removed web-server/browser wrapper).
- 4-step minimalist white interface with dual modes: Fluorescence Microscopy Grid and Flow Cytometry.
- Persistent project library (`~/.biofigure_studio_memory.json`) with `.bfproj` backup export/import.
- Zero-dependency pure-Python OOXML `.pptx` exporter generating independent editable PowerPoint shapes, images, rotated labels, scale bars, and L-arrows.
- Office clipboard copy (editable Word HTML table + 3× PNG), 300+ DPI PNG export, and vector SVG export.
- HiDPI-safe `NumericStepper` widgets and Windows one-click launcher (`run_win.bat`).
