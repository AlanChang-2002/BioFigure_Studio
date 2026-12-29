<p align="center">
  <img src="icon.png" alt="BioFigure Studio Icon" width="108" />
</p>

<h1 align="center">BioFigure Studio</h1>

<p align="center">
  <strong>Arrange fluorescence microscopy grids &amp; flow cytometry panels cleanly—without manually aligning images one by one.</strong>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="#downloads"><strong>Downloads</strong></a> ·
  <a href="#4-step-workflow">4-Step Workflow</a> ·
  <a href="#run-from-source">Run from Source</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/GUI-PyQt6-41CD52?logo=qt&logoColor=white" alt="PyQt6" />
  <img src="https://img.shields.io/badge/Platform-macOS%20%7C%20Windows%20%7C%20Linux-64748B" alt="Platforms" />
  <img src="https://img.shields.io/badge/License-GPL--3.0-15803D" alt="GPL-3.0 License" />
</p>

---

**BioFigure Studio** is a lightweight, native desktop tool built for life-science researchers. Drop in your microscopy or flow cytometry images, adjust labels and spacing in seconds, and export **fully editable PowerPoint (`.pptx`) slides**, Word tables, 300+ DPI PNGs, or vector SVGs—completely offline.

## Screenshots

### Fluorescence Microscopy Multi-Channel Grid
![Fluorescence Grid Mode](docs/screenshots/fluorescence_en.png)

### Flow Cytometry Layout (L-Arrows & Quadrant Callouts)
![Flow Cytometry Mode](docs/screenshots/flow_en.png)

---

## Highlights

- **Fluorescence Microscopy Grids**: Publication presets (`3×4`, `3×6`, `3×5` boxed labels, `2×4`), custom rows/columns, color-coded rotated channel labels, automatic aspect-fill cropping, panel letters (`A`/`B`/`C`), and flexible scale bars.
- **Flow Cytometry Panels**: Bold black or thin journal-style L-arrows, per-row X/Y axis labels, gating headers with underlines, right-side `% of Parent` labels, non-cropping aspect-contain scaling, and right-click UL/UR/LL/LR quadrant percentage overlays.
- **True Editable Office Export**: Built-in pure-Python OOXML exporter (no `python-pptx` required)—every image, text box, rotated channel label, scale bar, gating line, and L-arrow becomes an independent editable PowerPoint object. Also copies editable tables directly to Word and exports 300+ DPI PNG / vector SVG.
- **Native, Fast & Private**: Pure PyQt6 with instant launch and **100% local offline execution** (your experimental images never leave your computer). Automatically remembers your projects in `~/.biofigure_studio_memory.json` (with `.bfproj` backup/share) and supports live UI switching across 5 languages (`🌐` EN / 繁中 / 简中 / 日本語 / 한국어).

---

## 4-Step Workflow

```text
① Choose Layout / Grid  →  ② Drag Images to Slots  →  ③ Adjust Spacing & Labels  →  ④ Export Editable Office
```

1. **Choose Layout / Grid**: Pick a common publication preset or customize rows and columns with HiDPI-safe steppers.
2. **Drag Images to Slots**: Drag single or multiple images straight from Finder / File Explorer into the canvas (multi-select fills left-to-right, top-to-bottom), or click **Batch Add Images**.
3. **Adjust Spacing & Labels**: Fine-tune cell size, gaps, auto-centered group titles, channel colors, scale bars, or quadrant percentages.
4. **Export Editable Office**: Export a native `.pptx` slide with independent editable objects, copy to Word/PowerPoint, or save high-DPI PNG / vector SVG.

---

## Downloads

Download the prebuilt standalone app from [**GitHub Releases**](https://github.com/AlanChang-2002/BioFigure_Studio/releases) — **no Python installation required**:

| Platform | File | How to Run |
| :--- | :--- | :--- |
| **Windows** *(Single-file)* | `BioFigure-Studio-Windows-x64.exe` | Double-click to launch directly |
| **Windows** *(Fast-launch)* | `BioFigure-Studio-Windows-x64-portable.zip` | Unzip and run `BioFigure Studio.exe` (instant startup) |
| **macOS** *(Apple Silicon)* | `BioFigure-Studio-macOS-arm64.zip` | Unzip and open `BioFigure Studio.app` |
| **Linux** *(Portable)* | `BioFigure-Studio-Linux-x86_64.AppImage` | `chmod +x` and double-click / run |
| **Linux** *(Ubuntu / Debian)* | `BioFigure-Studio-Linux-amd64.deb` | `sudo apt install ./BioFigure-Studio-Linux-amd64.deb` |

<details>
<summary><strong>First-launch security prompt on macOS or Windows? Click for quick steps</strong></summary>

BioFigure Studio is open-source and runs **100% locally offline** (no images or data are ever uploaded). Because builds are not signed with paid Apple / Microsoft commercial certificates, your OS may show a one-time warning on first launch:

- **macOS**: Click **Done** → open **System Settings → Privacy & Security** → scroll to the bottom and click **Open Anyway** (or run `xattr -rd com.apple.quarantine "/Applications/BioFigure Studio.app"` in Terminal).
- **Windows**: Click **More info** → **Run anyway**.

</details>

---

## Run from Source

Requires **Python 3.10+** and `PyQt6` (the only runtime dependency).

### Windows (Download ZIP → One-Click)

1. Install **Python 3.10+** (check **"Add python.exe to PATH"**).
2. Click **`Code` → `Download ZIP`** on GitHub and **extract the archive**.
3. Double-click **`run_win.bat`** (auto-installs `PyQt6` on first run and launches without a console window).

### macOS / Linux / Windows (Terminal)

```bash
git clone https://github.com/AlanChang-2002/BioFigure_Studio.git
cd BioFigure_Studio

pip install -r requirements.txt
python main.py
```

Or install locally and launch from anywhere:

```bash
pip install -e .
biofigure-studio
```

---

## Project Structure & Contributing

<details>
<summary><strong>View project directory layout</strong></summary>

```text
BioFigure_Studio/
├── main.py                        # Native PyQt6 entry point
├── make_icons.py                  # Procedural HiDPI icon generator (PNG/ICO/ICNS)
├── biofigure_studio/
│   ├── __init__.py                # Package version metadata
│   ├── i18n.py                    # Multi-language engine (EN / zh_TW / zh_CN / JA / KO)
│   ├── models.py                  # Presets, state normalization & persistent JSON store
│   ├── renderer.py                # Unified geometry engine & QPainter rendering
│   ├── canvas_widget.py           # Interactive HiDPI drag-and-drop canvas & quad editor
│   ├── pptx_exporter.py           # Pure-Python OOXML (.pptx) editable object exporter
│   └── main_window.py             # 3-pane minimalist 4-step studio UI
├── docs/screenshots/              # Application preview screenshots
├── run_win.bat                    # Windows one-click launcher (for extracted ZIP / source)
├── requirements.txt               # Runtime dependencies (PyQt6)
├── pyproject.toml                 # Python packaging metadata
├── README*.md                     # Multi-language docs (EN / zh-TW / zh-CN / JA / KO)
├── CONTRIBUTING.md                # Contribution & translation guide
├── CHANGELOG.md                   # Release history
└── LICENSE                        # GNU GPL-3.0 License
```

</details>

- **Contributing & Translations**: Bug reports, PRs, and new UI languages are welcome—adding a language only requires editing [`biofigure_studio/i18n.py`](biofigure_studio/i18n.py). See [`CONTRIBUTING.md`](CONTRIBUTING.md).
- **Maintainer**: [AlanChang-2002](https://github.com/AlanChang-2002)
- **License**: [GNU General Public License v3.0 (GPL-3.0)](LICENSE), fully compatible with PyQt6.

---

*Developed with AI assistance.*
