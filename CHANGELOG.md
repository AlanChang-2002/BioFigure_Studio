# Changelog

All notable changes to **BioFigure Studio** will be documented in this file.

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
