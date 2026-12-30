"""Interactive HiDPI drag-and-drop figure canvas widget."""
from __future__ import annotations

import math
import os
import re
from typing import Any, Dict, List, Optional, Tuple

from PyQt6.QtCore import QByteArray, QMimeData, QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QDrag,
    QDragEnterEvent,
    QDragMoveEvent,
    QDropEvent,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QPixmap,
)
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QWidget,
)

from .i18n import DEFAULT_LANGUAGE, tr
from .renderer import ImageCache, compute_layout, render_figure

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".gif"}
MIME_CELL_SWAP = "application/x-biofigure-cell"

_QUAD_NUM_RE = re.compile(r"^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))\s*%?\s*$")
_NATURAL_SPLIT_RE = re.compile(r"(\d+)")


def natural_sort_paths(paths: List[str]) -> List[str]:
    """Sort file paths in human natural order (e.g. img1, img2, ..., img10)."""
    def _key(p: str):
        base = os.path.basename(p).lower()
        parts = _NATURAL_SPLIT_RE.split(base)
        return [int(tok) if tok.isdigit() else tok for tok in parts]
    return sorted(paths, key=_key)


def parse_quad_percentage(raw: str) -> Tuple[bool, str, Optional[float]]:
    """Validate and normalize a quadrant percentage input.

    Returns (is_valid, normalized_text, numeric_value_or_None).
    Empty string is valid and returns (True, "", None).
    Numeric values must lie within [0, 100].
    """
    txt = (raw or "").strip()
    if not txt:
        return True, "", None
    m = _QUAD_NUM_RE.match(txt)
    if not m:
        return False, txt, None
    num_str = m.group(1)
    try:
        val = float(num_str)
    except ValueError:
        return False, txt, None
    if not math.isfinite(val) or val < 0.0 or val > 100.0:
        return False, txt, None
    # Strip leading '+' and ensure '%' suffix
    clean_num = num_str.lstrip("+")
    if clean_num.startswith("."):
        clean_num = "0" + clean_num
    return True, f"{clean_num}%", val


class QuadEditDialog(QDialog):
    """Quick dialog to edit UL/UR/LL/LR percentage callouts on a Flow Cytometry cell."""

    def __init__(
        self,
        cell_title: str,
        values: Dict[str, str],
        lang: str = DEFAULT_LANGUAGE,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._lang = lang
        self.setWindowTitle(tr("quad_dialog_title", lang, title=cell_title))
        self.setMinimumWidth(300)
        form = QFormLayout(self)
        self.ul = QLineEdit(values.get("ul", ""))
        self.ur = QLineEdit(values.get("ur", ""))
        self.ll = QLineEdit(values.get("ll", ""))
        self.lr = QLineEdit(values.get("lr", ""))
        ph = tr("quad_placeholder", lang)
        for ed in (self.ul, self.ur, self.ll, self.lr):
            ed.setPlaceholderText(ph)
            ed.textChanged.connect(self._clear_error)
        form.addRow(tr("quad_ul", lang), self.ul)
        form.addRow(tr("quad_ur", lang), self.ur)
        form.addRow(tr("quad_ll", lang), self.ll)
        form.addRow(tr("quad_lr", lang), self.lr)

        self.lbl_error = QLabel("")
        self.lbl_error.setWordWrap(True)
        self.lbl_error.setStyleSheet("color: #DC2626; font-size: 11px; font-weight: 600;")
        self.lbl_error.setVisible(False)
        form.addRow(self.lbl_error)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        form.addRow(btns)

    def _clear_error(self) -> None:
        self.lbl_error.setVisible(False)
        for ed in (self.ul, self.ur, self.ll, self.lr):
            ed.setStyleSheet("")

    def validate_inputs(self) -> Tuple[bool, Dict[str, str], float]:
        """Validate all 4 fields; returns (ok, normalized_dict, sum_pct)."""
        fields = [("ul", self.ul), ("ur", self.ur), ("ll", self.ll), ("lr", self.lr)]
        normalized: Dict[str, str] = {}
        invalid_eds: List[QLineEdit] = []
        total = 0.0
        for key, ed in fields:
            ok, norm_txt, val = parse_quad_percentage(ed.text())
            if not ok:
                invalid_eds.append(ed)
            else:
                normalized[key] = norm_txt
                if val is not None:
                    total += val
        if invalid_eds:
            for ed in invalid_eds:
                ed.setStyleSheet("border: 1.5px solid #DC2626;")
            self.lbl_error.setText(tr("quad_err_invalid", self._lang))
            self.lbl_error.setVisible(True)
            invalid_eds[0].setFocus()
            return False, normalized, total
        return True, normalized, total

    def accept(self) -> None:
        ok, normalized, total = self.validate_inputs()
        if not ok:
            return
        if total > 101.0:
            ans = QMessageBox.question(
                self,
                tr("quad_warn_sum_title", self._lang),
                tr("quad_warn_sum_msg", self._lang, total=f"{total:.1f}"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
        self.ul.setText(normalized["ul"])
        self.ur.setText(normalized["ur"])
        self.ll.setText(normalized["ll"])
        self.lr.setText(normalized["lr"])
        super().accept()

    def get_values(self) -> Dict[str, str]:
        return {
            "ul": self.ul.text().strip(),
            "ur": self.ur.text().strip(),
            "ll": self.ll.text().strip(),
            "lr": self.lr.text().strip(),
        }


class FigureCanvasWidget(QWidget):
    """Live interactive figure canvas with Finder drag-and-drop, cell drag-swap, and keyboard shortcuts."""

    aboutToMutate = pyqtSignal()
    stateChanged = pyqtSignal()
    statusMessage = pyqtSignal(str)

    def __init__(self, cache: ImageCache, lang: str = DEFAULT_LANGUAGE, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.cache = cache
        self.lang: str = lang
        self.mode: str = "fluorescence"
        self.state: Dict[str, Any] = {}
        self.zoom: float = 1.0
        self.hover_key: Optional[str] = None
        self.selected_key: Optional[str] = None
        self._drag_start_pos: Optional[QPointF] = None
        self._drag_source_key: Optional[str] = None
        self._layout_cache: Dict[str, Any] = {"width": 800, "height": 600, "cells": []}
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_language(self, lang: str) -> None:
        self.lang = lang
        self.update()

    def set_model(self, mode: str, state: Dict[str, Any]) -> None:
        self.mode = mode
        self.state = state
        self.selected_key = None
        self.refresh_layout()

    def set_zoom(self, zoom: float) -> None:
        self.zoom = max(0.35, min(2.5, zoom))
        self.refresh_layout()

    def refresh_layout(self) -> None:
        if not self.state:
            return
        self._layout_cache = compute_layout(self.mode, self.state)
        w = int(round(self._layout_cache["width"] * self.zoom)) + 48
        h = int(round(self._layout_cache["height"] * self.zoom)) + 48
        self.setMinimumSize(QSize(w, h))
        self.resize(w, h)
        self.update()

    def _paper_origin(self) -> QPointF:
        lw = self._layout_cache["width"] * self.zoom
        lh = self._layout_cache["height"] * self.zoom
        ox = max(24.0, (self.width() - lw) / 2.0)
        oy = max(24.0, (self.height() - lh) / 2.0)
        return QPointF(ox, oy)

    def _hit_cell(self, pos: QPointF) -> Optional[Dict[str, Any]]:
        origin = self._paper_origin()
        lx = (pos.x() - origin.x()) / self.zoom
        ly = (pos.y() - origin.y()) / self.zoom
        for cell in self._layout_cache.get("cells", []):
            if cell["x"] <= lx <= cell["x"] + cell["w"] and cell["y"] <= ly <= cell["y"] + cell["h"]:
                return cell
        return None

    def paintEvent(self, event: QPaintEvent) -> None:
        if not self.state:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.fillRect(self.rect(), QColor("#F1F5F9"))

        origin = self._paper_origin()
        pw = self._layout_cache["width"] * self.zoom
        ph = self._layout_cache["height"] * self.zoom

        # Subtle paper shadow & border
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(15, 23, 42, 18))
        painter.drawRoundedRect(QRectF(origin.x() + 3, origin.y() + 4, pw, ph), 6, 6)

        painter.save()
        painter.translate(origin)
        painter.scale(self.zoom, self.zoom)
        render_figure(
            painter,
            self.mode,
            self.state,
            self.cache,
            hover_key=self.hover_key,
            selected_key=self.selected_key,
            show_placeholders=True,
            lang=self.lang,
        )
        painter.restore()

        painter.setPen(QColor("#CBD5E1"))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(QRectF(origin.x(), origin.y(), pw, ph))
        painter.end()

    def _extract_image_paths(self, mime) -> List[str]:
        if not mime.hasUrls():
            return []
        paths = []
        for url in mime.urls():
            p = url.toLocalFile()
            if p and os.path.isfile(p) and os.path.splitext(p)[1].lower() in IMAGE_EXTS:
                paths.append(p)
        return natural_sort_paths(paths) if len(paths) > 1 else paths

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        mime = event.mimeData()
        if mime.hasFormat(MIME_CELL_SWAP) or self._extract_image_paths(mime):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        cell = self._hit_cell(event.position())
        new_hover = cell["key"] if cell else None
        if new_hover != self.hover_key:
            self.hover_key = new_hover
            self.update()
        if cell is not None:
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event) -> None:
        self.hover_key = None
        self.update()

    def swap_cells(self, src_key: str, dst_key: str) -> bool:
        """Swap (or move) images and quadrant overlays between two cells."""
        if not src_key or not dst_key or src_key == dst_key:
            return False
        images = self.state.setdefault("images", {})
        src_img = images.get(src_key)
        dst_img = images.get(dst_key)
        quads = self.state.setdefault("quad_values", {}) if self.mode == "flow" else None
        src_q = quads.get(src_key) if quads is not None else None
        dst_q = quads.get(dst_key) if quads is not None else None

        if not src_img and not dst_img and not src_q and not dst_q:
            return False

        self.aboutToMutate.emit()
        if dst_img:
            images[src_key] = dst_img
        else:
            images.pop(src_key, None)
        if src_img:
            images[dst_key] = src_img
        else:
            images.pop(dst_key, None)

        if quads is not None:
            if dst_q is not None:
                quads[src_key] = dst_q
            else:
                quads.pop(src_key, None)
            if src_q is not None:
                quads[dst_key] = src_q
            else:
                quads.pop(dst_key, None)

        self.selected_key = dst_key
        self.stateChanged.emit()
        self.statusMessage.emit(tr("status_swapped_cells", self.lang))
        self.update()
        return True

    def place_images_from_cell(
        self,
        cell: Dict[str, Any],
        paths: List[str],
        status_key: str = "status_placed_images",
        show_warnings: bool = True,
    ) -> Dict[str, Any]:
        """Validate and place images sequentially starting at cell, reporting overflow/corrupt files."""
        cells = self._layout_cache.get("cells", [])
        start_idx = next((i for i, c in enumerate(cells) if c["key"] == cell["key"]), 0)
        valid_paths: List[str] = []
        corrupt_files: List[str] = []
        for p in paths:
            if self.cache.get(p) is not None:
                valid_paths.append(p)
            else:
                corrupt_files.append(os.path.basename(p) or p)

        available = max(0, len(cells) - start_idx)
        to_place = valid_paths[:available]
        overflow_count = max(0, len(valid_paths) - len(to_place))

        if to_place:
            self.aboutToMutate.emit()
            images = self.state.setdefault("images", {})
            for i, p in enumerate(to_place):
                images[cells[start_idx + i]["key"]] = p
            self.stateChanged.emit()
            self.update()

        placed = len(to_place)
        if overflow_count > 0:
            self.statusMessage.emit(
                tr("status_placed_overflow", self.lang, placed=placed, skipped=overflow_count)
            )
        elif placed > 0:
            self.statusMessage.emit(tr(status_key, self.lang, count=placed))

        if show_warnings and (overflow_count > 0 or corrupt_files):
            parts: List[str] = []
            if overflow_count > 0:
                parts.append(
                    tr(
                        "dlg_overflow_msg",
                        self.lang,
                        placed=placed,
                        skipped=overflow_count,
                        available=available,
                    )
                )
            if corrupt_files:
                preview = ", ".join(corrupt_files[:5])
                if len(corrupt_files) > 5:
                    preview += f" (+{len(corrupt_files) - 5})"
                parts.append(
                    tr("dlg_corrupt_drop_msg", self.lang, count=len(corrupt_files), files=preview)
                )
            QMessageBox.warning(
                self,
                tr("dlg_image_warning_title", self.lang),
                "\n\n".join(parts),
            )

        return {"placed": placed, "overflow": overflow_count, "corrupt": corrupt_files}

    def dropEvent(self, event: QDropEvent) -> None:
        self.hover_key = None
        cell = self._hit_cell(event.position())
        if cell is None:
            event.ignore()
            self.statusMessage.emit(tr("status_drop_outside", self.lang))
            self.update()
            return

        mime = event.mimeData()
        if mime.hasFormat(MIME_CELL_SWAP):
            src_key = bytes(mime.data(MIME_CELL_SWAP)).decode("utf-8", errors="ignore")
            self.swap_cells(src_key, cell["key"])
            event.acceptProposedAction()
            return

        paths = self._extract_image_paths(mime)
        if not paths:
            event.ignore()
            self.update()
            return
        self.place_images_from_cell(cell, paths, status_key="status_placed_images")
        event.acceptProposedAction()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if (
            self._drag_start_pos is not None
            and self._drag_source_key is not None
            and (event.buttons() & Qt.MouseButton.LeftButton)
        ):
            dist = (event.position() - self._drag_start_pos).manhattanLength()
            if dist >= QApplication.startDragDistance():
                src_key = self._drag_source_key
                self._drag_start_pos = None
                self._drag_source_key = None
                self._start_cell_drag(src_key)
                return

        cell = self._hit_cell(event.position())
        new_hover = cell["key"] if cell else None
        if new_hover != self.hover_key:
            self.hover_key = new_hover
            self.update()

    def _start_cell_drag(self, src_key: str) -> None:
        images = self.state.get("images", {})
        img_path = images.get(src_key, "")
        if not img_path:
            return
        drag = QDrag(self)
        mime = QMimeData()
        mime.setData(MIME_CELL_SWAP, QByteArray(src_key.encode("utf-8")))
        drag.setMimeData(mime)

        pm = self.cache.get(img_path)
        if pm is not None and not pm.isNull():
            thumb = pm.scaled(72, 72, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            framed = QPixmap(thumb.size())
            framed.fill(Qt.GlobalColor.transparent)
            p = QPainter(framed)
            p.setOpacity(0.85)
            p.drawPixmap(0, 0, thumb)
            p.setOpacity(1.0)
            p.setPen(QPen(QColor("#2563EB"), 2))
            p.drawRect(framed.rect().adjusted(1, 1, -1, -1))
            p.end()
            drag.setPixmap(framed)
            drag.setHotSpot(framed.rect().center())

        drag.exec(Qt.DropAction.MoveAction)
        self.hover_key = None
        self.update()

    def leaveEvent(self, event) -> None:
        self.hover_key = None
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        cell = self._hit_cell(event.position())
        if not cell:
            self.selected_key = None
            self._drag_start_pos = None
            self._drag_source_key = None
            self.update()
            return
        key = cell["key"]
        self.selected_key = key
        self.setFocus()
        self.update()

        if event.button() == Qt.MouseButton.LeftButton:
            images = self.state.get("images", {})
            if images.get(key):
                self._drag_start_pos = event.position()
                self._drag_source_key = key
            else:
                self._drag_start_pos = None
                self._drag_source_key = None
        elif event.button() == Qt.MouseButton.RightButton:
            self._drag_start_pos = None
            self._drag_source_key = None
            self._show_context_menu(cell, event.globalPosition().toPoint())

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_start_pos = None
        self._drag_source_key = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        cell = self._hit_cell(event.position())
        if not cell:
            return
        self.selected_key = cell["key"]
        self._drag_start_pos = None
        self._drag_source_key = None
        self.update()
        self._browse_for_cell(cell)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        key = event.key()
        if key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            if self.selected_key and self.selected_key in self.state.get("images", {}):
                self.aboutToMutate.emit()
                self.state.setdefault("images", {}).pop(self.selected_key, None)
                self.stateChanged.emit()
                self.statusMessage.emit(tr("status_removed_image", self.lang))
                self.update()
                event.accept()
                return
        elif key == Qt.Key.Key_Escape and self.selected_key is not None:
            self.selected_key = None
            self.update()
            event.accept()
            return
        elif key in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down):
            rows = int(self.state.get("rows", 1))
            cols = int(self.state.get("cols", 1))
            if self.selected_key and "," in self.selected_key:
                try:
                    r, c = (int(x) for x in self.selected_key.split(",", 1))
                except ValueError:
                    r, c = 0, 0
            else:
                r, c = 0, 0
            if key == Qt.Key.Key_Left:
                c = max(0, c - 1)
            elif key == Qt.Key.Key_Right:
                c = min(cols - 1, c + 1)
            elif key == Qt.Key.Key_Up:
                r = max(0, r - 1)
            elif key == Qt.Key.Key_Down:
                r = min(rows - 1, r + 1)
            self.selected_key = f"{r},{c}"
            self.update()
            event.accept()
            return
        super().keyPressEvent(event)

    def _browse_for_cell(self, cell: Dict[str, Any]) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            tr("dlg_pick_images_title", self.lang),
            "",
            tr("filter_images", self.lang),
        )
        if not files:
            return
        ordered = natural_sort_paths(files) if len(files) > 1 else files
        self.place_images_from_cell(cell, ordered, status_key="status_loaded_images")

    def _show_context_menu(self, cell: Dict[str, Any], global_pos) -> None:
        menu = QMenu(self)
        act_pick = menu.addAction(tr("ctx_pick_image", self.lang))
        act_clear = menu.addAction(tr("ctx_clear_image", self.lang))
        act_clear.setEnabled(bool(self.state.get("images", {}).get(cell["key"])))
        act_quad = None
        if self.mode == "flow":
            menu.addSeparator()
            act_quad = menu.addAction(tr("ctx_edit_quad", self.lang))

        chosen = menu.exec(global_pos)
        if chosen == act_pick:
            self._browse_for_cell(cell)
        elif chosen == act_clear:
            if cell["key"] in self.state.get("images", {}):
                self.aboutToMutate.emit()
                self.state.setdefault("images", {}).pop(cell["key"], None)
                self.stateChanged.emit()
                self.statusMessage.emit(tr("status_removed_image", self.lang))
                self.update()
        elif act_quad and chosen == act_quad:
            col_labels = self.state.get("col_labels", [])
            col_name = col_labels[cell["c"]] if cell["c"] < len(col_labels) else f"Col {cell['c'] + 1}"
            row_short = tr("row_label_short", self.lang, n=cell["r"] + 1)
            qv = self.state.setdefault("quad_values", {}).get(cell["key"], {})
            dlg = QuadEditDialog(f"{col_name} · {row_short}", qv, lang=self.lang, parent=self)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                self.aboutToMutate.emit()
                self.state.setdefault("quad_values", {})[cell["key"]] = dlg.get_values()
                self.state["show_quad_overlay"] = True
                self.stateChanged.emit()
                self.update()
