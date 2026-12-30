#!/usr/bin/env python3
"""Cross-platform CI smoke & regression test for BioFigure Studio (Windows, macOS & Linux)."""
from __future__ import annotations

import argparse
import json
import os
import string
import struct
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

from PyQt6.QtCore import QEvent, QMimeData, QPointF, QSize, Qt, QUrl
from PyQt6.QtGui import QColor, QDropEvent, QImage, QKeyEvent, QKeySequence, QMouseEvent, QPainter
from PyQt6.QtSvg import QSvgGenerator
from PyQt6.QtWidgets import QApplication, QFileDialog, QMessageBox

from biofigure_studio import __version__
from biofigure_studio.canvas_widget import QuadEditDialog, natural_sort_paths, parse_quad_percentage
from biofigure_studio.i18n import LANGUAGES, TRANSLATIONS
from biofigure_studio.main_window import AboutDialog, GITHUB_REPO_URL, MainWindow
from biofigure_studio.models import ProjectStore, has_custom_preset_content
from biofigure_studio.pptx_exporter import export_editable_pptx
from biofigure_studio.renderer import (
    ImageCache,
    compute_layout,
    inspect_invalid_images,
    render_figure,
    render_to_qimage,
)


def _read_png_dpi(path: Path) -> tuple[float, float]:
    """Read (dpi_x, dpi_y) from a PNG file's pHYs chunk using stdlib only."""
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "Not a valid PNG signature"
    pos = 8
    while pos + 8 <= len(data):
        length, ctype = struct.unpack(">I4s", data[pos : pos + 8])
        chunk = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"pHYs" and len(chunk) == 9:
            px_x, px_y, unit = struct.unpack(">IIB", chunk)
            assert unit == 1, f"Expected meter unit (1) in pHYs, got {unit}"
            return px_x * 0.0254, px_y * 0.0254
    raise AssertionError("PNG is missing pHYs DPI chunk")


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

    app = QApplication.instance() or QApplication(sys.argv)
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

        corrupt_img = tmp / "corrupt.png"
        corrupt_img.write_bytes(b"corrupted image bytes")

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

        # 2. Fluorescence presets + long labels + 300 DPI PNG / SVG / PPTX export
        win._switch_mode("fluorescence")
        for preset in ["standard_3x4", "standard_3x6", "boxed_3x5", "dual_2x4"]:
            win._apply_preset(preset, confirm=False)
            app.processEvents()
        st = win._active_state()
        st["col_labels"][0] = "Anti-phospho-ERK1/2 (Thr202/Tyr204) Treated"
        st["row_labels"][0] = "Phospho-p44/42 MAPK (Erk1/2)"
        st["images"]["0,0"] = sample_imgs[0]
        st["images"]["0,1"] = sample_imgs[1]
        st["images"]["1,0"] = sample_imgs[2]
        win._on_canvas_state_changed()
        app.processEvents()

        cache = ImageCache()
        lay = compute_layout("fluorescence", st)
        png_img = render_to_qimage("fluorescence", st, cache, scale=3.0, dpi=300)
        png_out = tmp / "fluoro.png"
        assert png_img.save(str(png_out)) and png_out.stat().st_size > 1000
        dpi_x, dpi_y = _read_png_dpi(png_out)
        assert abs(dpi_x - 300.0) < 0.5 and abs(dpi_y - 300.0) < 0.5, f"Unexpected PNG DPI: {(dpi_x, dpi_y)}"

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
            slide_xml = zf.read("ppt/slides/slide1.xml").decode("utf-8")
            assert 'wrap="square"' in slide_xml and "normAutofit" in slide_xml
            assert len([n for n in names if n.startswith("ppt/media/")]) == 3
            for n in names:
                if n.endswith((".xml", ".rels")):
                    ET.fromstring(zf.read(n))

        # 3. Preset keep-custom + Undo/Redo + Clear Images Undo
        assert has_custom_preset_content("fluorescence", st) is True
        win._apply_preset("standard_3x4", confirm=False, keep_custom=True)
        assert win._active_state()["col_labels"][0] == "Anti-phospho-ERK1/2 (Thr202/Tyr204) Treated"
        assert len(win._active_state()["images"]) == 3
        win._clear_images(confirm=False)
        assert len(win._active_state()["images"]) == 0
        win._undo()
        assert len(win._active_state()["images"]) == 3
        win._redo()
        assert len(win._active_state()["images"]) == 0
        win._undo()
        assert len(win._active_state()["images"]) == 3

        # 4. Canvas UX: single click selects without dialog, Delete removes, swap_cells works, drop outside ignored
        browse_called = []
        orig_browse = win.canvas._browse_for_cell
        win.canvas._browse_for_cell = lambda cell: browse_called.append(cell)
        try:
            c0 = win.canvas._layout_cache["cells"][0]
            origin = win.canvas._paper_origin()
            click_pt = QPointF(
                origin.x() + (c0["x"] + c0["w"] / 2) * win.canvas.zoom,
                origin.y() + (c0["y"] + c0["h"] / 2) * win.canvas.zoom,
            )
            ev_press = QMouseEvent(
                QEvent.Type.MouseButtonPress,
                click_pt,
                click_pt,
                Qt.MouseButton.LeftButton,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
            win.canvas.mousePressEvent(ev_press)
            assert win.canvas.selected_key == "0,0"
            assert not browse_called, "Single left-click should NOT open image picker dialog"
        finally:
            win.canvas._browse_for_cell = orig_browse

        # Drop outside cells must NOT overwrite slot 0,0
        before_00 = win._active_state()["images"]["0,0"]
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(sample_imgs[2])])
        drop_outside = QDropEvent(
            QPointF(2.0, 2.0),
            Qt.DropAction.CopyAction,
            mime,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        win.canvas.dropEvent(drop_outside)
        assert win._active_state()["images"]["0,0"] == before_00

        # Cell drag-swap & Delete key with Undo
        assert win.canvas.swap_cells("0,0", "0,1") is True
        assert win._active_state()["images"]["0,0"] == sample_imgs[1]
        assert win._active_state()["images"]["0,1"] == sample_imgs[0]
        win.canvas.selected_key = "0,0"
        win.canvas.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Delete, Qt.KeyboardModifier.NoModifier))
        assert "0,0" not in win._active_state()["images"]
        win._undo()
        assert win._active_state()["images"]["0,0"] == sample_imgs[1]

        # Overflow & corrupt drop reporting
        last_cell = win.canvas._layout_cache["cells"][-1]
        res = win.canvas.place_images_from_cell(
            last_cell,
            [sample_imgs[0], sample_imgs[1], str(corrupt_img)],
            show_warnings=False,
        )
        assert res["placed"] == 1 and res["overflow"] == 1 and len(res["corrupt"]) == 1

        # Missing & corrupt image detection
        win._active_state()["images"]["0,2"] = str(tmp / "missing_file.png")
        win._active_state()["images"]["0,3"] = str(corrupt_img)
        issues = inspect_invalid_images("fluorescence", win._active_state(), win.cache)
        reasons = {i["key"]: i["reason"] for i in issues}
        assert reasons.get("0,2") == "missing" and reasons.get("0,3") == "corrupt"
        win._active_state()["images"].pop("0,2", None)
        win._active_state()["images"].pop("0,3", None)

        # 5. Flow Cytometry presets + quadrant validation + PPTX export
        win._switch_mode("flow")
        for preset in ["bold_2x4", "journal_3x4", "bold_2x6"]:
            win._apply_preset(preset, confirm=False)
            app.processEvents()
        assert parse_quad_percentage("12.4")[0] is True and parse_quad_percentage("12.4")[1] == "12.4%"
        assert parse_quad_percentage("abc")[0] is False
        assert parse_quad_percentage("150%")[0] is False
        assert parse_quad_percentage("-1%")[0] is False
        qdlg = QuadEditDialog("Test", {"ul": "abc", "ur": "150%", "ll": "12.4", "lr": ""}, parent=win)
        ok_q, _, _ = qdlg.validate_inputs()
        assert ok_q is False
        qdlg.close()

        fst = win._active_state()
        fst["images"]["0,0"] = sample_imgs[0]
        fst["images"]["0,1"] = sample_imgs[1]
        fst["quad_values"]["0,0"] = {"ul": "1.2%", "ur": "28.5%", "ll": "65.0%", "lr": "5.3%"}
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

        # 6. Office clipboard export (HTML table + PNG)
        win._copy_office_clipboard()
        mime = app.clipboard().mimeData()
        assert mime.hasHtml() and "<table" in mime.html().lower(), "Missing HTML table on clipboard"
        assert mime.hasImage() and not mime.imageData().isNull(), "Missing PNG image on clipboard"

        # 7. Project CRUD + portable .bfproj bundle + malformed .bfproj rejection
        orig_count = len(win.store.projects)
        win.store.add_project("CI Test Flow", "flow")
        assert len(win.store.projects) == orig_count + 1
        win.store.active_project()["flow"]["images"]["0,0"] = sample_imgs[0]
        win.store.save()

        # Portable .bfproj bundle survives source image deletion
        bfproj = tmp / "backup.bfproj"
        exp_info = win.store.export_project(str(bfproj))
        assert bfproj.exists() and zipfile.is_zipfile(bfproj) and exp_info["embedded_count"] == 1
        os.unlink(sample_imgs[0])  # Delete original source file!
        imported = win.store.import_project(str(bfproj))
        assert len(win.store.projects) == orig_count + 2
        assert not win.store.last_import_missing
        extracted_path = imported["flow"]["images"]["0,0"]
        assert os.path.isfile(extracted_path) and not QImage(extracted_path).isNull()

        # Malformed .bfproj (missing 'name') MUST fail without bricking memory
        bad_bfproj = tmp / "missing_name.bfproj"
        bad_bfproj.write_text(json.dumps({"mode": "fluorescence", "fluorescence": {}}), encoding="utf-8")
        count_before = len(win.store.projects)
        failed = False
        try:
            win.store.import_project(str(bad_bfproj))
        except ValueError:
            failed = True
        assert failed, "Importing .bfproj missing 'name' must raise ValueError"
        assert len(win.store.projects) == count_before
        # Re-open from disk to prove startup is NOT bricked
        reopened = ProjectStore(path=mem_path)
        assert all("name" in p and p["name"] for p in reopened.projects)

        # Legacy JSON .bfproj with missing images reports last_import_missing
        legacy_bfproj = tmp / "legacy.bfproj"
        legacy_bfproj.write_text(
            json.dumps({
                "name": "Legacy Shared",
                "mode": "fluorescence",
                "fluorescence": {"images": {"0,0": "/nonexistent/moved_img.png"}},
            }),
            encoding="utf-8",
        )
        win.store.import_project(str(legacy_bfproj))
        assert len(win.store.last_import_missing) == 1
        assert win.store.delete_active() is True
        # 8. Redo shortcuts deduplicated (no ambiguous Ctrl+Y on Windows/Linux) + natural sort
        redo_portable = [
            seq.toString(QKeySequence.SequenceFormat.PortableText)
            for seq in win.act_redo.shortcuts()
        ]
        assert len(redo_portable) == len(set(redo_portable)), f"Duplicate Redo shortcuts: {redo_portable}"
        assert "Ctrl+Y" in redo_portable and "Ctrl+Shift+Z" in redo_portable, f"Missing Redo bindings: {redo_portable}"
        assert natural_sort_paths(["img10.png", "img2.png", "img1.png", "img11.png"]) == [
            "img1.png", "img2.png", "img10.png", "img11.png"
        ]

        # 9. Export .bfproj & SVG error handling on unwritable paths (must show error dialog, never abort)
        win.store.add_project("Export Test Clean", "fluorescence")
        win._load_active_project_into_ui()
        win._active_state()["images"]["0,0"] = sample_imgs[1]
        orig_get_save = QFileDialog.getSaveFileName
        orig_critical = QMessageBox.critical
        critical_calls = []
        try:
            QMessageBox.critical = lambda *args, **kwargs: critical_calls.append(args)
            bad_bf_target = str(tmp / "nonexistent_dir_xyz" / "out.bfproj")
            QFileDialog.getSaveFileName = lambda *args, **kwargs: (bad_bf_target, "")
            win._export_project_file()
            assert len(critical_calls) == 1, "Failed .bfproj export must report critical error dialog"

            bad_svg_target = str(tmp / "nonexistent_dir_xyz" / "out.svg")
            QFileDialog.getSaveFileName = lambda *args, **kwargs: (bad_svg_target, "")
            win._export_svg()
            assert len(critical_calls) == 2, "Failed SVG export must report critical error dialog"
            assert not Path(bad_svg_target).exists()

            good_svg_target = str(tmp / "verified_export.svg")
            QFileDialog.getSaveFileName = lambda *args, **kwargs: (good_svg_target, "")
            win._export_svg()
            assert len(critical_calls) == 2, "Valid SVG export should not trigger critical dialog"
            assert Path(good_svg_target).exists() and Path(good_svg_target).stat().st_size > 200
            ET.fromstring(Path(good_svg_target).read_text(encoding="utf-8"))
        finally:
            QFileDialog.getSaveFileName = orig_get_save
            QMessageBox.critical = orig_critical

        # 10. .bfproj ZIP entry count limit (zip-bomb guard)
        bomb_bfproj = tmp / "too_many_entries.bfproj"
        with zipfile.ZipFile(bomb_bfproj, "w") as zf:
            zf.writestr("project.json", json.dumps({"name": "Bomb", "mode": "fluorescence", "fluorescence": {}}))
            for idx in range(260):
                zf.writestr(f"assets/{idx:03d}.png", b"x")
        bomb_rejected = False
        try:
            win.store.import_project(str(bomb_bfproj))
        except ValueError:
            bomb_rejected = True
        assert bomb_rejected, "Archive exceeding file-count safety limit must be rejected"

        win.close()

        # 11. Concurrent two-window save preserves both different-project edits AND same-project conflicts
        s1 = ProjectStore(path=mem_path)
        s2 = ProjectStore(path=mem_path)
        s1.add_project("Window 1 Project", "fluorescence")
        s2.active_project()["name"] = "Window 2 Edited"
        s2.save()
        s3 = ProjectStore(path=mem_path)
        names_on_disk = {p["name"] for p in s3.projects}
        assert "Window 1 Project" in names_on_disk, "Window 2 overwrote Window 1's new project!"
        assert "Window 2 Edited" in names_on_disk, "Window 2's edit was lost!"

        # Same-project concurrent edit: BOTH edits preserved via automatic Conflict Copy
        c1 = ProjectStore(path=mem_path)
        c2 = ProjectStore(path=mem_path)
        c1.active_project()["fluorescence"]["col_labels"][0] = "SameProj From A"
        c1.save()
        c2.active_project()["fluorescence"]["col_labels"][0] = "SameProj From B"
        c2.save()
        assert len(c2.last_save_conflicts) == 1, f"Expected 1 conflict copy, got {c2.last_save_conflicts}"
        c3 = ProjectStore(path=mem_path)
        all_col0 = {p["fluorescence"]["col_labels"][0] for p in c3.projects}
        assert "SameProj From A" in all_col0 and "SameProj From B" in all_col0, (
            f"Same-project conflict lost an edit! col_labels[0] values: {all_col0}"
        )

        # 12. Corrupted memory.json creates .bak backup before resetting
        corrupt_mem = tmp / "corrupt_memory.json"
        corrupt_mem.write_text("{truncated json!!!", encoding="utf-8")
        recovered = ProjectStore(path=corrupt_mem)
        assert recovered.recovery_backup_path is not None and recovered.recovery_backup_path.exists()
        assert recovered.recovery_backup_path.read_text(encoding="utf-8") == "{truncated json!!!"
        recovered.save()
        assert recovered.recovery_backup_path.exists()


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

    print("[2/3] Running functional GUI & regression tests...")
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
