"""Interactive HiDPI drag-and-drop figure canvas widget."""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QDragEnterEvent, QDragMoveEvent, QDropEvent, QMouseEvent, QPainter, QPaintEvent
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QLineEdit,
    QMenu,
    QWidget,
)

from .i18n import DEFAULT_LANGUAGE, tr
from .renderer import ImageCache, compute_layout, render_figure

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".gif"}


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
        self.setWindowTitle(tr("quad_dialog_title", lang, title=cell_title))
        self.setMinimumWidth(280)
        form = QFormLayout(self)
        self.ul = QLineEdit(values.get("ul", ""))
        self.ur = QLineEdit(values.get("ur", ""))
        self.ll = QLineEdit(values.get("ll", ""))
        self.lr = QLineEdit(values.get("lr", ""))
        ph = tr("quad_placeholder", lang)
        for ed in (self.ul, self.ur, self.ll, self.lr):
            ed.setPlaceholderText(ph)
        form.addRow(tr("quad_ul", lang), self.ul)
        form.addRow(tr("quad_ur", lang), self.ur)
        form.addRow(tr("quad_ll", lang), self.ll)
        form.addRow(tr("quad_lr", lang), self.lr)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        form.addRow(btns)

    def get_values(self) -> Dict[str, str]:
        return {
            "ul": self.ul.text().strip(),
            "ur": self.ur.text().strip(),
            "ll": self.ll.text().strip(),
            "lr": self.lr.text().strip(),
        }


class FigureCanvasWidget(QWidget):
    """Live interactive figure canvas with Finder drag-and-drop and click-to-place."""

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
        self._layout_cache: Dict[str, Any] = {"width": 800, "height": 600, "cells": []}
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_language(self, lang: str) -> None:
        self.lang = lang
        self.update()

    def set_model(self, mode: str, state: Dict[str, Any]) -> None:
        self.mode = mode
        self.state = state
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
        return paths

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if self._extract_image_paths(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        cell = self._hit_cell(event.position())
        new_hover = cell["key"] if cell else None
        if new_hover != self.hover_key:
            self.hover_key = new_hover
            self.update()
        event.acceptProposedAction()

    def dragLeaveEvent(self, event) -> None:
        self.hover_key = None
        self.update()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = self._extract_image_paths(event.mimeData())
        self.hover_key = None
        if not paths:
            return
        cell = self._hit_cell(event.position())
        start_idx = 0
        cells = self._layout_cache.get("cells", [])
        if cell:
            for idx, c in enumerate(cells):
                if c["key"] == cell["key"]:
                    start_idx = idx
                    break
        images = self.state.setdefault("images", {})
        placed = 0
        for i, p in enumerate(paths):
            if start_idx + i >= len(cells):
                break
            images[cells[start_idx + i]["key"]] = p
            placed += 1
        self.stateChanged.emit()
        self.statusMessage.emit(tr("status_placed_images", self.lang, count=placed))
        self.update()
        event.acceptProposedAction()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        cell = self._hit_cell(event.position())
        new_hover = cell["key"] if cell else None
        if new_hover != self.hover_key:
            self.hover_key = new_hover
            self.update()

    def leaveEvent(self, event) -> None:
        self.hover_key = None
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        cell = self._hit_cell(event.position())
        if not cell:
            self.selected_key = None
            self.update()
            return
        key = cell["key"]
        self.selected_key = key
        self.update()

        if event.button() == Qt.MouseButton.LeftButton:
            self._browse_for_cell(cell)
        elif event.button() == Qt.MouseButton.RightButton:
            self._show_context_menu(cell, event.globalPosition().toPoint())

    def _browse_for_cell(self, cell: Dict[str, Any]) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            tr("dlg_pick_images_title", self.lang),
            "",
            tr("filter_images", self.lang),
        )
        if not files:
            return
        cells = self._layout_cache.get("cells", [])
        start_idx = next((i for i, c in enumerate(cells) if c["key"] == cell["key"]), 0)
        images = self.state.setdefault("images", {})
        placed = 0
        for i, p in enumerate(files):
            if start_idx + i >= len(cells):
                break
            images[cells[start_idx + i]["key"]] = p
            placed += 1
        self.stateChanged.emit()
        self.statusMessage.emit(tr("status_loaded_images", self.lang, count=placed))
        self.update()

    def _show_context_menu(self, cell: Dict[str, Any], global_pos) -> None:
        menu = QMenu(self)
        act_pick = menu.addAction(tr("ctx_pick_image", self.lang))
        act_clear = menu.addAction(tr("ctx_clear_image", self.lang))
        act_quad = None
        if self.mode == "flow":
            menu.addSeparator()
            act_quad = menu.addAction(tr("ctx_edit_quad", self.lang))

        chosen = menu.exec(global_pos)
        if chosen == act_pick:
            self._browse_for_cell(cell)
        elif chosen == act_clear:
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
                self.state.setdefault("quad_values", {})[cell["key"]] = dlg.get_values()
                self.state["show_quad_overlay"] = True
                self.stateChanged.emit()
                self.update()
