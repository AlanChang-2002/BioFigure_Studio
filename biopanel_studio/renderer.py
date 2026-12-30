"""Unified layout geometry & QPainter rendering engine for Fluorescence and Flow Cytometry."""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional, Tuple

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetricsF,
    QGuiApplication,
    QImage,
    QImageReader,
    QPainter,
    QPen,
    QPixmap,
    QPolygonF,
)

from .i18n import DEFAULT_LANGUAGE, tr

# Allow large microscopy images (e.g. 6000x6000 16-bit TIFF) to load without hitting Qt6's 256MB cap
try:
    QImageReader.setAllocationLimit(0)
except Exception:
    pass


def load_qimage(path: str) -> QImage:
    """Load an image with EXIF auto-orientation and normalized RGB/ARGB format."""
    if not path or not os.path.isfile(path):
        return QImage()
    reader = QImageReader(path)
    reader.setAutoTransform(True)
    img = reader.read()
    if img.isNull():
        return img
    if img.format() == QImage.Format.Format_CMYK8888:
        img = img.convertToFormat(QImage.Format.Format_ARGB32)
    return img


class ImageCache:
    """Caches loaded QPixmap objects (with EXIF orientation applied) keyed by (filepath, mtime, size)."""

    def __init__(self) -> None:
        self._cache: Dict[str, Tuple[int, int, Optional[QPixmap]]] = {}

    def get(self, path: str) -> Optional[QPixmap]:
        if not path or not os.path.isfile(path):
            return None
        try:
            st = os.stat(path)
            sig = (st.st_mtime_ns, st.st_size)
        except OSError:
            return None
        cached = self._cache.get(path)
        if cached and cached[0] == sig[0] and cached[1] == sig[1]:
            return cached[2]
        img = load_qimage(path)
        if img.isNull():
            self._cache[path] = (sig[0], sig[1], None)
            return None
        pm = QPixmap.fromImage(img)
        if pm.isNull():
            self._cache[path] = (sig[0], sig[1], None)
            return None
        self._cache[path] = (sig[0], sig[1], pm)
        return pm

    def invalidate(self, path: Optional[str] = None) -> None:
        if path is None:
            self._cache.clear()
        else:
            self._cache.pop(path, None)


def inspect_invalid_images(
    mode: str,
    st: Dict[str, Any],
    cache: Optional[ImageCache] = None,
) -> List[Dict[str, Any]]:
    """Return active grid cells whose assigned image file is missing or unreadable/corrupt."""
    layout = compute_layout(mode, st)
    images = st.get("images", {}) or {}
    issues: List[Dict[str, Any]] = []
    for cell in layout.get("cells", []):
        key = cell["key"]
        raw_path = (images.get(key) or "").strip()
        if not raw_path:
            continue
        if not os.path.isfile(raw_path):
            issues.append({
                "key": key,
                "r": cell["r"],
                "c": cell["c"],
                "path": raw_path,
                "reason": "missing",
            })
        else:
            ok = (cache.get(raw_path) is not None) if cache is not None else (not load_qimage(raw_path).isNull())
            if not ok:
                issues.append({
                    "key": key,
                    "r": cell["r"],
                    "c": cell["c"],
                    "path": raw_path,
                    "reason": "corrupt",
                })
    return issues


def _draw_image_cover(painter: QPainter, rect: QRectF, pm: QPixmap) -> None:
    """Draw pixmap filling rect (aspect-fill / center-crop) with smooth scaling."""
    if pm.isNull() or rect.width() <= 0 or rect.height() <= 0:
        return
    pw, ph = pm.width(), pm.height()
    rw, rh = rect.width(), rect.height()
    src_ratio = pw / ph
    dst_ratio = rw / rh
    if src_ratio > dst_ratio:
        crop_w = ph * dst_ratio
        src = QRectF((pw - crop_w) / 2.0, 0.0, crop_w, float(ph))
    else:
        crop_h = pw / dst_ratio
        src = QRectF(0.0, (ph - crop_h) / 2.0, float(pw), crop_h)
    painter.drawPixmap(rect, pm, src)


def _draw_image_contain(painter: QPainter, rect: QRectF, pm: QPixmap) -> None:
    """Draw pixmap fitting inside rect without cropping (ideal for Flow Cytometry plots)."""
    if pm.isNull() or rect.width() <= 0 or rect.height() <= 0:
        return
    pw, ph = pm.width(), pm.height()
    rw, rh = rect.width(), rect.height()
    scale = min(rw / pw, rh / ph)
    dw, dh = pw * scale, ph * scale
    dx = rect.x() + (rw - dw) / 2.0
    dy = rect.y() + (rh - dh) / 2.0
    painter.drawPixmap(QRectF(dx, dy, dw, dh), pm, QRectF(0.0, 0.0, float(pw), float(ph)))


def _needs_multiline_header(texts: List[str], font_family: str, font_size: float, bold: bool, avail_w: float) -> bool:
    """Return True if any header text exceeds single-line width in avail_w."""
    if not texts or avail_w <= 0:
        return False
    if QGuiApplication.instance() is not None:
        f = QFont(font_family)
        f.setPixelSize(max(8, int(round(font_size))))
        f.setBold(bold)
        fm = QFontMetricsF(f)
        for t in texts:
            if t and fm.horizontalAdvance(t) > avail_w - 4.0:
                return True
        return False
    # Fallback heuristic without GUI app
    approx_chars = max(1.0, avail_w / max(6.0, font_size * 0.6))
    return any(len(t or "") > approx_chars for t in texts)


def _fit_font_for_rect(
    text: str,
    base_font: QFont,
    rect: QRectF,
    align_flags: int,
    min_px: float = 7.0,
) -> Tuple[QFont, int]:
    """Choose a font size and wrap flags so long labels fit inside rect without clipping."""
    if not text or rect.width() <= 2.0 or rect.height() <= 2.0:
        return base_font, align_flags

    start_px = max(min_px, float(base_font.pixelSize() if base_font.pixelSize() > 0 else 12))
    avail_w = max(2.0, rect.width() - 2.0)
    avail_h = max(2.0, rect.height() - 1.0)

    # 1. Fast path: single line at base size
    f = QFont(base_font)
    f.setPixelSize(int(round(start_px)))
    fm = QFontMetricsF(f)
    if "\n" not in text and fm.horizontalAdvance(text) <= avail_w and fm.height() <= avail_h + 2.0:
        return f, align_flags

    # 2. Try word wrap first, then shrink pixel size progressively until width & height fit
    wrap_flags = int(align_flags) | int(Qt.TextFlag.TextWordWrap)
    px = start_px
    while px >= min_px:
        f = QFont(base_font)
        f.setPixelSize(max(1, int(round(px))))
        fm = QFontMetricsF(f)
        br = fm.boundingRect(QRectF(0.0, 0.0, avail_w, 10000.0), wrap_flags, text)
        if br.width() <= avail_w + 1.0 and br.height() <= avail_h + 1.0:
            return f, wrap_flags
        px -= 1.0 if px > 12.0 else 0.5

    # 3. Last resort at minimum size: allow breaking anywhere inside ultra-long unbroken tokens
    f = QFont(base_font)
    f.setPixelSize(max(1, int(round(min_px))))
    return f, int(align_flags) | int(Qt.TextFlag.TextWrapAnywhere)


def _draw_fitted_text(
    painter: QPainter,
    rect: QRectF,
    text: str,
    font: QFont,
    color: QColor,
    align_flags: int = int(Qt.AlignmentFlag.AlignCenter),
    min_px: float = 7.0,
) -> None:
    if not text:
        return
    fitted_font, flags = _fit_font_for_rect(text, font, rect, align_flags, min_px=min_px)
    painter.save()
    painter.setFont(fitted_font)
    painter.setPen(color)
    painter.drawText(rect, flags, text)
    painter.restore()


def compute_fluoro_layout(st: Dict[str, Any]) -> Dict[str, Any]:
    rows = int(st["rows"])
    cols = int(st["cols"])
    cw = float(st["cell_w"])
    ch = float(st["cell_h"])
    cgap = float(st["col_gap"])
    rgap = float(st["row_gap"])
    boxed = st.get("label_style") == "boxed"
    col_fs = float(st.get("col_font_size", 16))
    row_fs = float(st.get("row_font_size", 16))
    font_family = st.get("font_family", "Arial")
    bold = bool(st.get("bold_labels", True))

    pad = 26.0
    col_multiline = _needs_multiline_header(st.get("col_labels", [])[:cols], font_family, col_fs, bold, cw)
    row_multiline = _needs_multiline_header(st.get("row_labels", [])[:rows], font_family, row_fs, bold, ch)

    base_left_w = max(36.0, row_fs * 2.1) if boxed else max(34.0, row_fs * 1.9)
    left_label_w = max(base_left_w, row_fs * 2.95) if row_multiline else base_left_w
    left_gap = 8.0 if boxed else 6.0
    base_top_h = max(32.0, col_fs * 1.9)
    top_header_h = max(base_top_h, col_fs * 2.85) if col_multiline else base_top_h

    grid_x = pad + left_label_w + left_gap
    grid_y = pad + top_header_h
    grid_w = cols * cw + max(0, cols - 1) * cgap
    grid_h = rows * ch + max(0, rows - 1) * rgap

    total_w = grid_x + grid_w + pad
    total_h = grid_y + grid_h + pad

    cells = []
    for r in range(rows):
        for c in range(cols):
            x = grid_x + c * (cw + cgap)
            y = grid_y + r * (ch + rgap)
            cells.append({"r": r, "c": c, "x": x, "y": y, "w": cw, "h": ch, "key": f"{r},{c}"})

    col_headers = []
    for c in range(cols):
        x = grid_x + c * (cw + cgap)
        col_headers.append({
            "c": c,
            "text": st["col_labels"][c],
            "x": x,
            "y": pad,
            "w": cw,
            "h": top_header_h - 4.0,
            "color": "#0F172A",
            "font_size": col_fs,
            "bold": bold,
        })

    row_labels = []
    for r in range(rows):
        y = grid_y + r * (ch + rgap)
        row_labels.append({
            "r": r,
            "text": st["row_labels"][r],
            "x": pad,
            "y": y,
            "w": left_label_w,
            "h": ch,
            "color": st["row_colors"][r],
            "font_size": row_fs,
            "bold": bold,
            "boxed": boxed,
        })

    scale_bars = []
    scale_mode = st.get("scale_mode", "last_cell")
    if st.get("show_scale_bar", True) and scale_mode != "none":
        bar_pct = max(8.0, min(50.0, float(st.get("scale_width_pct", 22)))) / 100.0
        bar_w = cw * bar_pct
        bar_h = max(3.5, ch * 0.026)
        s_fs = max(10.0, min(15.0, ch * 0.078))
        targets = cells if scale_mode == "all_cells" else ([cells[-1]] if cells else [])
        for cell in targets:
            bx = cell["x"] + cell["w"] - bar_w - 10.0
            by = cell["y"] + cell["h"] - bar_h - 8.0
            scale_bars.append({
                "r": cell["r"],
                "c": cell["c"],
                "bar_x": bx,
                "bar_y": by,
                "bar_w": bar_w,
                "bar_h": bar_h,
                "text": st.get("scale_text", "100 μm"),
                "text_x": bx - 16.0,
                "text_y": by - s_fs * 1.45,
                "text_w": bar_w + 32.0,
                "text_h": s_fs * 1.35,
                "font_size": s_fs,
            })

    panel_letter = None
    pl = (st.get("panel_letter") or "").strip()
    if pl:
        panel_letter = {
            "text": pl,
            "x": pad * 0.45,
            "y": pad * 0.55,
            "w": left_label_w + 10.0,
            "h": top_header_h,
            "font_size": col_fs + 5.0,
        }

    return {
        "mode": "fluorescence",
        "width": total_w,
        "height": total_h,
        "cells": cells,
        "col_headers": col_headers,
        "row_labels": row_labels,
        "scale_bars": scale_bars,
        "panel_letter": panel_letter,
    }


def compute_flow_layout(st: Dict[str, Any]) -> Dict[str, Any]:
    rows = int(st["rows"])
    cols = int(st["cols"])
    cw = float(st["cell_w"])
    ch = float(st["cell_h"])
    cgap = float(st["col_gap"])
    rgap = float(st["row_gap"])

    arrow_style = st.get("arrow_style", "bold")
    bold_arrow = arrow_style == "bold"
    show_col = bool(st.get("show_col_headers", True))
    show_gating = bool(st.get("show_gating_header", False))
    show_right = bool(st.get("show_right_label", False))

    col_fs = float(st.get("col_font_size", 16))
    axis_fs = float(st.get("axis_font_size", 15))
    gating_fs = float(st.get("gating_font_size", 13))
    font_family = st.get("font_family", "Arial")

    pad = 26.0
    y_texts = [(st["row_configs"][r].get("y_label") or "") for r in range(rows)]
    y_multiline = _needs_multiline_header(y_texts, font_family, axis_fs, bold_arrow, ch)
    y_label_w = max(30.0, axis_fs * (2.8 if y_multiline else 1.8))
    arrow_margin_l = 16.0 if bold_arrow else 14.0
    arrow_margin_b = 12.0 if bold_arrow else 10.0
    x_label_h = max(24.0, axis_fs * 1.6)
    right_w = max(28.0, axis_fs * 1.8) if show_right else 0.0
    arrow_ext_r = 22.0
    arrow_ext_t = 18.0

    grid_x = pad + y_label_w + arrow_margin_l
    grid_w = cols * cw + max(0, cols - 1) * cgap
    total_w = grid_x + grid_w + arrow_ext_r + right_w + pad

    col_multiline = show_col and _needs_multiline_header(st.get("col_labels", [])[:cols], font_family, col_fs, True, cw)
    base_col_h = max(28.0, col_fs * 1.7)
    col_header_h = (max(base_col_h, col_fs * 2.8) if col_multiline else base_col_h) if show_col else 0.0
    gating_h = max(26.0, gating_fs * 2.0) if show_gating else 0.0

    cells = []
    col_headers = []
    row_blocks = []
    quad_labels = []

    y_cursor = pad
    # If gating header AND col headers are both enabled, put col headers once at very top
    if show_col and show_gating:
        for c in range(cols):
            cx = grid_x + c * (cw + cgap)
            col_headers.append({
                "r": 0,
                "c": c,
                "text": st["col_labels"][c],
                "x": cx,
                "y": y_cursor,
                "w": cw,
                "h": col_header_h - 4.0,
                "color": st.get("col_header_color", "#0F172A"),
                "font_size": col_fs,
                "bold": True,
            })
        y_cursor += col_header_h + 4.0

    for r in range(rows):
        rcfg = st["row_configs"][r]
        block_top = y_cursor

        if show_col and not show_gating:
            for c in range(cols):
                cx = grid_x + c * (cw + cgap)
                col_headers.append({
                    "r": r,
                    "c": c,
                    "text": st["col_labels"][c],
                    "x": cx,
                    "y": block_top,
                    "w": cw,
                    "h": col_header_h - 2.0,
                    "color": st.get("col_header_color", "#0F172A"),
                    "font_size": col_fs,
                    "bold": True,
                })
            cell_y = block_top + col_header_h + 4.0
        elif show_gating:
            cell_y = block_top + gating_h + 8.0
        else:
            cell_y = block_top + arrow_ext_t

        for c in range(cols):
            cx = grid_x + c * (cw + cgap)
            key = f"{r},{c}"
            cells.append({"r": r, "c": c, "x": cx, "y": cell_y, "w": cw, "h": ch, "key": key})

            if st.get("show_quad_overlay", False):
                qv = st.get("quad_values", {}).get(key, {})
                qfs = float(st.get("quad_font_size", 16))
                qcol = st.get("quad_color", "#C81E1E")
                q_positions = {
                    "ul": (cx + cw * 0.14, cell_y + ch * 0.18),
                    "ur": (cx + cw * 0.56, cell_y + ch * 0.18),
                    "ll": (cx + cw * 0.14, cell_y + ch * 0.62),
                    "lr": (cx + cw * 0.56, cell_y + ch * 0.62),
                }
                for pos, (qx, qy) in q_positions.items():
                    txt = (qv.get(pos) or "").strip()
                    if txt:
                        quad_labels.append({
                            "r": r,
                            "c": c,
                            "pos": pos,
                            "text": txt,
                            "x": qx,
                            "y": qy,
                            "w": cw * 0.34,
                            "h": qfs * 1.5,
                            "color": qcol,
                            "font_size": qfs,
                        })

        # L-shaped axes around this row
        ax_x = grid_x - arrow_margin_l * 0.55
        ax_y = cell_y + ch + arrow_margin_b * 0.6
        y_arrow = {
            "x1": ax_x,
            "y1": ax_y,
            "x2": ax_x,
            "y2": cell_y - (14.0 if bold_arrow else 10.0),
            "width": 4.2 if bold_arrow else 1.6,
        }
        x_arrow = {
            "x1": ax_x,
            "y1": ax_y,
            "x2": grid_x + grid_w + arrow_ext_r - 4.0,
            "y2": ax_y,
            "width": 4.2 if bold_arrow else 1.6,
        }

        gating_line_w = min(grid_w, max(220.0, cw * 2.4))
        row_blocks.append({
            "r": r,
            "panel_letter": {
                "text": (rcfg.get("panel_letter") or "").strip(),
                "x": pad * 0.5,
                "y": block_top - 4.0,
                "w": 28.0,
                "h": 28.0,
                "font_size": col_fs + 5.0,
            },
            "gating": {
                "show": show_gating,
                "text": (rcfg.get("gating_text") or "").strip(),
                "x": ax_x + 4.0,
                "y": block_top + 2.0,
                "w": gating_line_w,
                "h": gating_h - 4.0,
                "line_y": block_top + gating_h - 1.0,
                "line_x1": ax_x + 2.0,
                "line_x2": ax_x + gating_line_w,
                "font_size": gating_fs,
            },
            "y_arrow": y_arrow,
            "x_arrow": x_arrow,
            "y_label": {
                "text": (rcfg.get("y_label") or "").strip(),
                "x": pad * 0.55,
                "y": cell_y,
                "w": y_label_w,
                "h": ch,
                "font_size": axis_fs,
                "bold": bold_arrow,
            },
            "x_label": {
                "text": (rcfg.get("x_label") or "").strip(),
                "x": grid_x if bold_arrow else ax_x + 2.0,
                "y": ax_y + 5.0,
                "w": grid_w if bold_arrow else max(180.0, grid_w * 0.6),
                "h": x_label_h,
                "align": "center" if bold_arrow else "left",
                "font_size": axis_fs,
                "bold": bold_arrow,
            },
            "right_label": {
                "show": show_right,
                "text": (rcfg.get("right_label") or "").strip(),
                "x": grid_x + grid_w + arrow_ext_r + 2.0,
                "y": cell_y,
                "w": right_w,
                "h": ch,
                "font_size": axis_fs - 1.0,
            },
        })

        y_cursor = ax_y + x_label_h + rgap

    total_h = y_cursor - rgap + pad
    return {
        "mode": "flow",
        "width": total_w,
        "height": total_h,
        "cells": cells,
        "col_headers": col_headers,
        "row_blocks": row_blocks,
        "quad_labels": quad_labels,
    }


def compute_layout(mode: str, st: Dict[str, Any]) -> Dict[str, Any]:
    if mode == "flow":
        return compute_flow_layout(st)
    return compute_fluoro_layout(st)


def _draw_rotated_text(
    painter: QPainter,
    rect: QRectF,
    text: str,
    font: QFont,
    color: QColor,
    angle: float = -90.0,
) -> None:
    if not text:
        return
    # After 90 deg rotation, width & height swap
    draw_rect = QRectF(-rect.height() / 2.0, -rect.width() / 2.0, rect.height(), rect.width())
    fitted_font, flags = _fit_font_for_rect(text, font, draw_rect, int(Qt.AlignmentFlag.AlignCenter))
    painter.save()
    painter.setFont(fitted_font)
    painter.setPen(color)
    cx = rect.center().x()
    cy = rect.center().y()
    painter.translate(cx, cy)
    painter.rotate(angle)
    painter.drawText(draw_rect, flags, text)
    painter.restore()


def _draw_arrow(painter: QPainter, x1: float, y1: float, x2: float, y2: float, width: float, bold: bool) -> None:
    painter.save()
    pen = QPen(QColor("#0F172A"), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.MiterJoin)
    painter.setPen(pen)
    painter.setBrush(QBrush(QColor("#0F172A")))

    dx, dy = x2 - x1, y2 - y1
    length = (dx * dx + dy * dy) ** 0.5
    if length < 1e-3:
        painter.restore()
        return
    ux, uy = dx / length, dy / length
    head_len = 13.0 if bold else 9.0
    head_w = 5.5 if bold else 3.2

    # Line stops at base of arrowhead
    bx, by = x2 - ux * head_len, y2 - uy * head_len
    painter.drawLine(QPointF(x1, y1), QPointF(bx, by))

    if bold:
        px, py = -uy * head_w, ux * head_w
        poly = QPolygonF([
            QPointF(x2, y2),
            QPointF(bx + px, by + py),
            QPointF(bx - px, by - py),
        ])
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPolygon(poly)
    else:
        px, py = -uy * head_w, ux * head_w
        painter.drawLine(QPointF(x2, y2), QPointF(bx + px, by + py))
        painter.drawLine(QPointF(x2, y2), QPointF(bx - px, by - py))
    painter.restore()


def _draw_broken_image_placeholder(
    painter: QPainter,
    rect: QRectF,
    raw_path: str,
    font_family: str,
    is_hover: bool,
    is_sel: bool,
    lang: str,
) -> None:
    """Draw a distinct red warning slot when an assigned image is missing or corrupted."""
    is_missing = not os.path.isfile(raw_path)
    painter.save()
    painter.fillRect(rect, QColor("#FEE2E2") if is_hover else QColor("#FEF2F2"))
    border_color = QColor("#2563EB") if is_sel else QColor("#DC2626")
    pen = QPen(border_color, 2.2 if (is_hover or is_sel) else 1.6, Qt.PenStyle.DashLine)
    painter.setPen(pen)
    painter.drawRect(rect.adjusted(1, 1, -1, -1))

    f1 = QFont(font_family)
    f1.setPixelSize(12)
    f1.setBold(True)
    title = tr("placeholder_missing_img" if is_missing else "placeholder_corrupt_img", lang)
    _draw_fitted_text(
        painter,
        rect.adjusted(6, 10, -6, -rect.height() * 0.42),
        f"⚠ {title}",
        f1,
        QColor("#B91C1C"),
        int(Qt.AlignmentFlag.AlignCenter),
        min_px=8.0,
    )

    fname = os.path.basename(raw_path) or raw_path
    if len(fname) > 28:
        fname = fname[:13] + "…" + fname[-12:]
    f2 = QFont(font_family)
    f2.setPixelSize(10)
    _draw_fitted_text(
        painter,
        rect.adjusted(6, rect.height() * 0.52, -6, -6),
        fname,
        f2,
        QColor("#7F1D1D"),
        int(Qt.AlignmentFlag.AlignCenter),
        min_px=7.0,
    )
    painter.restore()


def render_figure(
    painter: QPainter,
    mode: str,
    st: Dict[str, Any],
    cache: ImageCache,
    hover_key: Optional[str] = None,
    selected_key: Optional[str] = None,
    show_placeholders: bool = True,
    lang: str = DEFAULT_LANGUAGE,
) -> Dict[str, Any]:
    """Render the entire figure onto painter in logical layout coordinates."""
    layout = compute_layout(mode, st)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    # Clean white background
    painter.fillRect(QRectF(0, 0, layout["width"], layout["height"]), QColor("#FFFFFF"))

    font_family = st.get("font_family", "Arial")
    images = st.get("images", {})

    if mode == "fluorescence":
        # Panel letter
        pl = layout.get("panel_letter")
        if pl:
            f = QFont(font_family)
            f.setPixelSize(int(pl["font_size"]))
            f.setBold(True)
            _draw_fitted_text(
                painter,
                QRectF(pl["x"], pl["y"], pl["w"], pl["h"]),
                pl["text"],
                f,
                QColor("#0F172A"),
                int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            )

        # Column headers
        for ch in layout["col_headers"]:
            f = QFont(font_family)
            f.setPixelSize(int(ch["font_size"]))
            f.setBold(ch["bold"])
            _draw_fitted_text(
                painter,
                QRectF(ch["x"], ch["y"], ch["w"], ch["h"]),
                ch["text"],
                f,
                QColor(ch["color"]),
                int(Qt.AlignmentFlag.AlignCenter),
            )

        # Row labels
        for rl in layout["row_labels"]:
            rect = QRectF(rl["x"], rl["y"], rl["w"], rl["h"])
            if rl["boxed"]:
                painter.save()
                painter.setBrush(QColor("#D1D5DB"))
                painter.setPen(QPen(QColor("#9CA3AF"), 1.0))
                painter.drawRoundedRect(rect, 3.0, 3.0)
                painter.restore()
            f = QFont(font_family)
            f.setPixelSize(int(rl["font_size"]))
            f.setBold(rl["bold"])
            _draw_rotated_text(painter, rect, rl["text"], f, QColor(rl["color"]), -90.0)

        # Cells
        for cell in layout["cells"]:
            rect = QRectF(cell["x"], cell["y"], cell["w"], cell["h"])
            key = cell["key"]
            raw_path = (images.get(key) or "").strip()
            pm = cache.get(raw_path) if raw_path else None
            if pm:
                _draw_image_cover(painter, rect, pm)
            elif show_placeholders and raw_path:
                _draw_broken_image_placeholder(
                    painter, rect, raw_path, font_family, key == hover_key, key == selected_key, lang
                )
            elif show_placeholders:
                painter.save()
                is_hover = key == hover_key
                is_sel = key == selected_key
                painter.fillRect(rect, QColor("#EFF6FF") if is_hover else QColor("#F8FAFC"))
                pen = QPen(
                    QColor("#2563EB") if (is_hover or is_sel) else QColor("#CBD5E1"),
                    2.0 if (is_hover or is_sel) else 1.2,
                    Qt.PenStyle.DashLine,
                )
                painter.setPen(pen)
                painter.drawRect(rect.adjusted(1, 1, -1, -1))

                # Subtle cell caption
                f1 = QFont(font_family)
                f1.setPixelSize(12)
                f1.setBold(True)
                col_name = st["col_labels"][cell["c"]]
                row_name = st["row_labels"][cell["r"]]
                _draw_fitted_text(
                    painter,
                    rect.adjusted(6, 6, -6, -rect.height() * 0.35),
                    f"{col_name}\n{row_name}",
                    f1,
                    QColor("#475569"),
                    int(Qt.AlignmentFlag.AlignCenter),
                    min_px=8.0,
                )
                f2 = QFont(font_family)
                f2.setPixelSize(11)
                _draw_fitted_text(
                    painter,
                    rect.adjusted(6, rect.height() * 0.58, -6, -6),
                    tr("placeholder_fluoro", lang),
                    f2,
                    QColor("#94A3B8"),
                    int(Qt.AlignmentFlag.AlignCenter),
                    min_px=8.0,
                )
                painter.restore()
            else:
                painter.fillRect(rect, QColor("#0F172A"))

            if show_placeholders and (key == hover_key or key == selected_key) and pm:
                painter.save()
                painter.setPen(QPen(QColor("#2563EB"), 2.5))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRect(rect.adjusted(1, 1, -1, -1))
                painter.restore()

        # Scale bars
        for sb in layout["scale_bars"]:
            painter.save()
            painter.fillRect(QRectF(sb["bar_x"], sb["bar_y"], sb["bar_w"], sb["bar_h"]), QColor("#FFFFFF"))
            if sb["text"]:
                f = QFont(font_family)
                f.setPixelSize(int(sb["font_size"]))
                f.setBold(True)
                painter.setFont(f)
                # Subtle dark shadow for readability
                painter.setPen(QColor(0, 0, 0, 160))
                painter.drawText(
                    QRectF(sb["text_x"] + 1, sb["text_y"] + 1, sb["text_w"], sb["text_h"]),
                    Qt.AlignmentFlag.AlignCenter,
                    sb["text"],
                )
                painter.setPen(QColor("#FFFFFF"))
                painter.drawText(
                    QRectF(sb["text_x"], sb["text_y"], sb["text_w"], sb["text_h"]),
                    Qt.AlignmentFlag.AlignCenter,
                    sb["text"],
                )
            painter.restore()

    else:  # FLOW CYTOMETRY
        bold_arrow = st.get("arrow_style", "bold") == "bold"

        # Column headers
        for ch in layout["col_headers"]:
            f = QFont(font_family)
            f.setPixelSize(int(ch["font_size"]))
            f.setBold(ch["bold"])
            _draw_fitted_text(
                painter,
                QRectF(ch["x"], ch["y"], ch["w"], ch["h"]),
                ch["text"],
                f,
                QColor(ch["color"]),
                int(Qt.AlignmentFlag.AlignCenter),
            )

        # Cells
        for cell in layout["cells"]:
            rect = QRectF(cell["x"], cell["y"], cell["w"], cell["h"])
            key = cell["key"]
            raw_path = (images.get(key) or "").strip()
            pm = cache.get(raw_path) if raw_path else None
            if pm:
                _draw_image_contain(painter, rect, pm)
            elif show_placeholders and raw_path:
                _draw_broken_image_placeholder(
                    painter, rect, raw_path, font_family, key == hover_key, key == selected_key, lang
                )
            elif show_placeholders:
                painter.save()
                is_hover = key == hover_key
                is_sel = key == selected_key
                painter.fillRect(rect, QColor("#EFF6FF") if is_hover else QColor("#FAFAFA"))
                pen = QPen(
                    QColor("#2563EB") if (is_hover or is_sel) else QColor("#CBD5E1"),
                    2.0 if (is_hover or is_sel) else 1.2,
                    Qt.PenStyle.DashLine,
                )
                painter.setPen(pen)
                painter.drawRect(rect.adjusted(1, 1, -1, -1))
                # Subtle flow quadrant guide lines inside empty placeholder
                qpen = QPen(QColor("#E2E8F0"), 1.0, Qt.PenStyle.DotLine)
                painter.setPen(qpen)
                painter.drawLine(QPointF(rect.center().x(), rect.top() + 8), QPointF(rect.center().x(), rect.bottom() - 8))
                painter.drawLine(QPointF(rect.left() + 8, rect.center().y()), QPointF(rect.right() - 8, rect.center().y()))

                f1 = QFont(font_family)
                f1.setPixelSize(12)
                f1.setBold(True)
                col_name = st["col_labels"][cell["c"]]
                row_short = tr("row_label_short", lang, n=cell["r"] + 1)
                _draw_fitted_text(
                    painter,
                    rect.adjusted(6, 6, -6, -rect.height() * 0.35),
                    f"{col_name}\n{row_short}",
                    f1,
                    QColor("#475569"),
                    int(Qt.AlignmentFlag.AlignCenter),
                    min_px=8.0,
                )
                f2 = QFont(font_family)
                f2.setPixelSize(11)
                _draw_fitted_text(
                    painter,
                    rect.adjusted(6, rect.height() * 0.58, -6, -6),
                    tr("placeholder_flow", lang),
                    f2,
                    QColor("#94A3B8"),
                    int(Qt.AlignmentFlag.AlignCenter),
                    min_px=8.0,
                )
                painter.restore()
            else:
                painter.save()
                painter.setPen(QPen(QColor("#CBD5E1"), 1.0))
                painter.drawRect(rect)
                painter.restore()

            if show_placeholders and (key == hover_key or key == selected_key) and pm:
                painter.save()
                painter.setPen(QPen(QColor("#2563EB"), 2.5))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRect(rect.adjusted(1, 1, -1, -1))
                painter.restore()

        # Quadrant % overlays
        for ql in layout["quad_labels"]:
            f = QFont(font_family)
            f.setPixelSize(int(ql["font_size"]))
            f.setBold(True)
            _draw_fitted_text(
                painter,
                QRectF(ql["x"], ql["y"], ql["w"], ql["h"]),
                ql["text"],
                f,
                QColor(ql["color"]),
                int(Qt.AlignmentFlag.AlignCenter),
                min_px=8.0,
            )

        # Row blocks: panel letter, gating header + underline, L-arrows, Y/X/Right labels
        for rb in layout["row_blocks"]:
            pl = rb["panel_letter"]
            if pl["text"]:
                f = QFont(font_family)
                f.setPixelSize(int(pl["font_size"]))
                f.setBold(True)
                _draw_fitted_text(
                    painter,
                    QRectF(pl["x"], pl["y"], pl["w"], pl["h"]),
                    pl["text"],
                    f,
                    QColor("#0F172A"),
                    int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                )

            gt = rb["gating"]
            if gt["show"] and gt["text"]:
                f = QFont(font_family)
                f.setPixelSize(int(gt["font_size"]))
                f.setBold(False)
                _draw_fitted_text(
                    painter,
                    QRectF(gt["x"], gt["y"], gt["w"], gt["h"]),
                    gt["text"],
                    f,
                    QColor("#0F172A"),
                    int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                )
                painter.setPen(QPen(QColor("#0F172A"), 1.2))
                painter.drawLine(QPointF(gt["line_x1"], gt["line_y"]), QPointF(gt["line_x2"], gt["line_y"]))

            ya = rb["y_arrow"]
            xa = rb["x_arrow"]
            _draw_arrow(painter, ya["x1"], ya["y1"], ya["x2"], ya["y2"], ya["width"], bold_arrow)
            _draw_arrow(painter, xa["x1"], xa["y1"], xa["x2"], xa["y2"], xa["width"], bold_arrow)

            yl = rb["y_label"]
            if yl["text"]:
                f = QFont(font_family)
                f.setPixelSize(int(yl["font_size"]))
                f.setBold(yl["bold"])
                _draw_rotated_text(painter, QRectF(yl["x"], yl["y"], yl["w"], yl["h"]), yl["text"], f, QColor("#0F172A"), -90.0)

            xl = rb["x_label"]
            if xl["text"]:
                f = QFont(font_family)
                f.setPixelSize(int(xl["font_size"]))
                f.setBold(xl["bold"])
                align = (
                    int(Qt.AlignmentFlag.AlignCenter)
                    if xl["align"] == "center"
                    else int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                )
                _draw_fitted_text(painter, QRectF(xl["x"], xl["y"], xl["w"], xl["h"]), xl["text"], f, QColor("#0F172A"), align)

            rl = rb["right_label"]
            if rl["show"] and rl["text"]:
                f = QFont(font_family)
                f.setPixelSize(int(rl["font_size"]))
                f.setBold(False)
                _draw_rotated_text(painter, QRectF(rl["x"], rl["y"], rl["w"], rl["h"]), rl["text"], f, QColor("#0F172A"), -90.0)

    return layout


def render_to_qimage(
    mode: str,
    st: Dict[str, Any],
    cache: ImageCache,
    scale: float = 3.0,
    dpi: int = 300,
) -> QImage:
    layout = compute_layout(mode, st)
    w = max(1, int(round(layout["width"] * scale)))
    h = max(1, int(round(layout["height"] * scale)))
    img = QImage(w, h, QImage.Format.Format_ARGB32)
    img.fill(QColor("#FFFFFF"))
    dpm = int(round(max(72, dpi) / 0.0254))
    img.setDotsPerMeterX(dpm)
    img.setDotsPerMeterY(dpm)
    painter = QPainter(img)
    painter.scale(scale, scale)
    render_figure(painter, mode, st, cache, show_placeholders=False)
    painter.end()
    return img
