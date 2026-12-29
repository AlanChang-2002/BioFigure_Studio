#!/usr/bin/env python3
"""Cross-platform CI smoke test for BioFigure Studio (Windows & macOS)."""
from __future__ import annotations

import argparse
import os
import string
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PyQt6.QtCore import QSize
from PyQt6.QtGui import QColor, QImage, QPainter
from PyQt6.QtSvg import QSvgGenerator
from PyQt6.QtWidgets import QApplication

from biofigure_studio import __version__
from biofigure_studio.i18n import LANGUAGES, TRANSLATIONS
from biofigure_studio.main_window import AboutDialog, GITHUB_REPO_URL, MainWindow
from biofigure_studio.pptx_exporter import export_editable_pptx
from biofigure_studio.renderer import ImageCache, compute_layout, render_figure, render_to_qimage


def verify_i18n_parity() -> None:
    en = TRANSLATIONS["en"]
    fmt = string.Formatter()
    for code, _ in LANGUAGES:
        cur = TRANSLATIONS[code]
        assert set(cur) == set(en), f"Translation key mismatch in {code}"
        for key in en:
            p1 = {f for _, f, _, _ in fmt.parse(en[key]) if f is not None}
            p2 = {f for _, f, _, _ in fmt.parse(cur[key]) if f is not None}
            assert p1 == p2, f"Placeholder mismatch in {code}.{key}: {p1} vs {p2}"


def verify_app_functionality() -> None:
    assert __version__.startswith("v"), f"Unexpected __version__: {__version__}"
    assert GITHUB_REPO_URL.endswith("/BioFigure_Studio"), f"Unexpected repo URL: {GITHUB_REPO_URL}"

    icon_path = ROOT / "icon.png"
    assert icon_path.exists(), f"Missing icon.png at {icon_path}"

    app = QApplication(sys.argv)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp_str:
        tmp = Path(tmp_str)
        mem_path = tmp / "memory.json"

        # Verify PNG, JPEG, and TIFF image codecs work on this OS
        sample_imgs = []
        for ext, color in [("png", "#16A34A"), ("jpg", "#DC2626"), ("tif", "#2563EB")]:
            img = QImage(320, 240, QImage.Format.Format_ARGB32)
            img.fill(QColor(color))
            out = tmp / f"sample.{ext}"
            assert img.save(str(out)), f"Failed to save sample {ext} image"
            sample_imgs.append(str(out))

        win = MainWindow(icon_path=icon_path, memory_path=mem_path)
        win.show()
        app.processEvents()

        # 1. Live switching across all 5 languages + About dialog
        for code, _ in LANGUAGES:
            idx = win.cmb_lang.findData(code)
            assert idx >= 0, f"Language {code} missing from selector"
            win.cmb_lang.setCurrentIndex(idx)
            app.processEvents()
            assert win.store.get_language() == code
            dlg = AboutDialog(code, icon_path=icon_path, parent=win)
            dlg.close()

        # 2. Fluorescence presets + PNG/JPG/TIFF + PNG/SVG/PPTX export
        win._switch_mode("fluorescence")
        for preset in ["standard_3x4", "standard_3x6", "boxed_3x5", "dual_2x4"]:
            win._apply_preset(preset)
            app.processEvents()
        st = win._active_state()
        st["images"]["0,0"] = sample_imgs[0]
        st["images"]["0,1"] = sample_imgs[1]
        st["images"]["1,0"] = sample_imgs[2]
        win._on_canvas_state_changed()
        app.processEvents()

        cache = ImageCache()
        lay = compute_layout("fluorescence", st)
        png_img = render_to_qimage("fluorescence", st, cache, scale=3.0)
        png_out = tmp / "fluoro.png"
        assert png_img.save(str(png_out)) and png_out.stat().st_size > 1000

        svg_out = tmp / "fluoro.svg"
        gen = QSvgGenerator()
        gen.setFileName(str(svg_out))
        gen.setSize(QSize(int(lay["width"]), int(lay["height"])))
        sp = QPainter(gen)
        render_figure(sp, "fluorescence", st, cache, show_placeholders=False)
        sp.end()
        del sp, gen
        assert svg_out.exists() and svg_out.stat().st_size > 500
        ET.fromstring(svg_out.read_text(encoding="utf-8"))

        pptx_fluoro = tmp / "fluoro.pptx"
        export_editable_pptx("fluorescence", st, str(pptx_fluoro))
        assert pptx_fluoro.exists() and pptx_fluoro.stat().st_size > 2000
        with zipfile.ZipFile(pptx_fluoro) as zf:
            names = zf.namelist()
            assert "ppt/slides/slide1.xml" in names
            assert len([n for n in names if n.startswith("ppt/media/")]) == 3
            for n in names:
                if n.endswith((".xml", ".rels")):
                    ET.fromstring(zf.read(n))

        # 3. Flow Cytometry presets + quadrant labels + PPTX export
        win._switch_mode("flow")
        for preset in ["bold_2x4", "journal_3x4", "bold_2x6"]:
            win._apply_preset(preset)
            app.processEvents()
        fst = win._active_state()
        fst["images"]["0,0"] = sample_imgs[0]
        fst["images"]["0,1"] = sample_imgs[1]
        quad_key = next((k for k in fst if "quad" in k and isinstance(fst[k], dict)), None)
        assert quad_key is not None, f"Missing quadrant dict in {list(fst.keys())}"
        fst[quad_key]["0,0"] = {"ul": "1.2%", "ur": "28.5%", "ll": "65.0%", "lr": "5.3%"}
        win._on_canvas_state_changed()
        app.processEvents()

        pptx_flow = tmp / "flow.pptx"
        export_editable_pptx("flow", fst, str(pptx_flow))
        assert pptx_flow.exists() and pptx_flow.stat().st_size > 2000
        with zipfile.ZipFile(pptx_flow) as zf:
            names = zf.namelist()
            assert len([n for n in names if n.startswith("ppt/media/")]) == 2
            for n in names:
                if n.endswith((".xml", ".rels")):
                    ET.fromstring(zf.read(n))

        # 4. Office clipboard export (HTML table + PNG)
        win._copy_office_clipboard()
        mime = app.clipboard().mimeData()
        assert mime.hasHtml() and "<table" in mime.html().lower(), "Missing HTML table on clipboard"
        assert mime.hasImage() and not mime.imageData().isNull(), "Missing PNG image on clipboard"

        # 5. Project CRUD + .bfproj backup/import + JSON persistence
        orig_count = len(win.store.projects)
        win.store.add_project("CI Test Flow", "flow")
        assert len(win.store.projects) == orig_count + 1
        win.store.duplicate_active()
        assert len(win.store.projects) == orig_count + 2
        win.store.rename_active("CI Renamed")
        assert win.store.active_project()["name"] == "CI Renamed"
        bfproj = tmp / "backup.bfproj"
        win.store.export_project(str(bfproj))
        assert bfproj.exists()
        win.store.import_project(str(bfproj))
        assert len(win.store.projects) == orig_count + 3
        assert win.store.delete_active() is True
        win._clear_images()
        assert mem_path.exists()

        win.close()


def verify_built_binary(binary_path: Path, wait_seconds: float = 6.0) -> None:
    assert binary_path.exists(), f"Built binary not found: {binary_path}"
    assert binary_path.stat().st_size > 100_000, f"Built binary looks too small: {binary_path}"

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp_home:
        env = os.environ.copy()
        env["HOME"] = tmp_home
        env["USERPROFILE"] = tmp_home
        env["QT_QPA_PLATFORM"] = "offscreen"

        proc = subprocess.Popen(
            [str(binary_path)],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        time.sleep(wait_seconds)
        rc = proc.poll()

        if rc is not None:
            out, err = proc.communicate(timeout=5)
            raise AssertionError(
                f"Built binary exited unexpectedly with code {rc}!\n"
                f"STDOUT:\n{out}\nSTDERR:\n{err}"
            )

        # Cleanly terminate the running app (including PyInstaller --onefile child process on Windows)
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        else:
            proc.terminate()
        try:
            proc.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()


def main() -> int:
    parser = argparse.ArgumentParser(description="BioFigure Studio CI smoke test")
    parser.add_argument("--binary", type=Path, help="Optional path to built executable to launch-test")
    parser.add_argument("--wait", type=float, default=6.0, help="Seconds to keep binary alive")
    args = parser.parse_args()

    print("[1/3] Checking i18n translation parity...")
    verify_i18n_parity()

    print("[2/3] Running functional GUI & export tests...")
    verify_app_functionality()

    if args.binary:
        print(f"[3/3] Launch-testing built binary: {args.binary}")
        verify_built_binary(args.binary, wait_seconds=args.wait)
    else:
        print("[3/3] Skipped binary launch test (--binary not provided).")

    print("SMOKE_TEST_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
