"""Unified layout geometry & QPainter rendering engine for Fluorescence and Flow Cytometry."""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional, Tuple

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)

from .i18n import DEFAULT_LANGUAGE, tr


class ImageCache:
    """Caches loaded QPixmap objects keyed by (filepath, mtime)."""

    def __init__(self) -> None:
        self._cache: Dict[str, Tuple[float, QPixmap]] = {}

    def get(self, path: str) -> Optional[QPixmap]:
        if not path or not os.path.isfile(path):
            return None
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            return None
        cached = self._cache.get(path)
        if cached and cached[0] == mtime:
            return cached[1]
        pm = QPixmap(path)
        if pm.isNull():
            return None
        self._cache[path] = (mtime, pm)
        return pm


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

    pad = 26.0
    left_label_w = max(36.0, row_fs * 2.1) if boxed else max(34.0, row_fs * 1.9)
    left_gap = 8.0 if boxed else 6.0
    top_header_h = max(32.0, col_fs * 1.9)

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
            "bold": bool(st.get("bold_labels", True)),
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
            "bold": bool(st.get("bold_labels", True)),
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

    pad = 26.0
    y_label_w = max(30.0, axis_fs * 1.8)
    arrow_margin_l = 16.0 if bold_arrow else 14.0
    arrow_margin_b = 12.0 if bold_arrow else 10.0
    x_label_h = max(24.0, axis_fs * 1.6)
    right_w = max(28.0, axis_fs * 1.8) if show_right else 0.0
    arrow_ext_r = 22.0
    arrow_ext_t = 18.0

    grid_x = pad + y_label_w + arrow_margin_l
    grid_w = cols * cw + max(0, cols - 1) * cgap
    total_w = grid_x + grid_w + arrow_ext_r + right_w + pad

    col_header_h = max(28.0, col_fs * 1.7) if show_col else 0.0
    gating_h = max(26.0, gating_fs * 2.0) if show_gating else 0.0
    row_top_extra = max(arrow_ext_t, gating_h) + (col_header_h if (show_col and not show_gating) else 0.0)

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

        gating_line_w = min(grid_w * 0.55, max(220.0, cw * 2.1))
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
                "w": grid_w if bold_arrow else max(120.0, cw * 0.9),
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
    painter.save()
    painter.setFont(font)
    painter.setPen(color)
    cx = rect.center().x()
    cy = rect.center().y()
    painter.translate(cx, cy)
    painter.rotate(angle)
    # After 90 deg rotation, width & height swap
    draw_rect = QRectF(-rect.height() / 2.0, -rect.width() / 2.0, rect.height(), rect.width())
    painter.drawText(draw_rect, Qt.AlignmentFlag.AlignCenter, text)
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
            painter.setFont(f)
            painter.setPen(QColor("#0F172A"))
            painter.drawText(
                QRectF(pl["x"], pl["y"], pl["w"], pl["h"]),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                pl["text"],
            )

        # Column headers
        for ch in layout["col_headers"]:
            f = QFont(font_family)
            f.setPixelSize(int(ch["font_size"]))
            f.setBold(ch["bold"])
            painter.setFont(f)
            painter.setPen(QColor(ch["color"]))
            painter.drawText(
                QRectF(ch["x"], ch["y"], ch["w"], ch["h"]),
                Qt.AlignmentFlag.AlignCenter,
                ch["text"],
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
            pm = cache.get(images.get(key, ""))
            if pm:
                _draw_image_cover(painter, rect, pm)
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
                painter.setFont(f1)
                painter.setPen(QColor("#475569"))
                col_name = st["col_labels"][cell["c"]]
                row_name = st["row_labels"][cell["r"]]
                painter.drawText(
                    rect.adjusted(6, 0, -6, -18),
                    Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                    f"{col_name}\n{row_name}",
                )
                f2 = QFont(font_family)
                f2.setPixelSize(11)
                painter.setFont(f2)
                painter.setPen(QColor("#94A3B8"))
                painter.drawText(
                    rect.adjusted(6, 36, -6, 0),
                    Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                    tr("placeholder_fluoro", lang),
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
            painter.setFont(f)
            painter.setPen(QColor(ch["color"]))
            painter.drawText(
                QRectF(ch["x"], ch["y"], ch["w"], ch["h"]),
                Qt.AlignmentFlag.AlignCenter,
                ch["text"],
            )

        # Cells
        for cell in layout["cells"]:
            rect = QRectF(cell["x"], cell["y"], cell["w"], cell["h"])
            key = cell["key"]
            pm = cache.get(images.get(key, ""))
            if pm:
                _draw_image_contain(painter, rect, pm)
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
                painter.setFont(f1)
                painter.setPen(QColor("#475569"))
                col_name = st["col_labels"][cell["c"]]
                row_short = tr("row_label_short", lang, n=cell["r"] + 1)
                painter.drawText(rect.adjusted(6, 0, -6, -16), Qt.AlignmentFlag.AlignCenter, f"{col_name}\n{row_short}")
                f2 = QFont(font_family)
                f2.setPixelSize(11)
                painter.setFont(f2)
                painter.setPen(QColor("#94A3B8"))
                painter.drawText(
                    rect.adjusted(6, 36, -6, 0),
                    Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                    tr("placeholder_flow", lang),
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
            painter.setFont(f)
            painter.setPen(QColor(ql["color"]))
            painter.drawText(
                QRectF(ql["x"], ql["y"], ql["w"], ql["h"]),
                Qt.AlignmentFlag.AlignCenter,
                ql["text"],
            )

        # Row blocks: panel letter, gating header + underline, L-arrows, Y/X/Right labels
        for rb in layout["row_blocks"]:
            pl = rb["panel_letter"]
            if pl["text"]:
                f = QFont(font_family)
                f.setPixelSize(int(pl["font_size"]))
                f.setBold(True)
                painter.setFont(f)
                painter.setPen(QColor("#0F172A"))
                painter.drawText(
                    QRectF(pl["x"], pl["y"], pl["w"], pl["h"]),
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                    pl["text"],
                )

            gt = rb["gating"]
            if gt["show"] and gt["text"]:
                f = QFont(font_family)
                f.setPixelSize(int(gt["font_size"]))
                f.setBold(False)
                painter.setFont(f)
                painter.setPen(QColor("#0F172A"))
                painter.drawText(
                    QRectF(gt["x"], gt["y"], gt["w"], gt["h"]),
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                    gt["text"],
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
                painter.setFont(f)
                painter.setPen(QColor("#0F172A"))
                align = Qt.AlignmentFlag.AlignCenter if xl["align"] == "center" else (Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                painter.drawText(QRectF(xl["x"], xl["y"], xl["w"], xl["h"]), align, xl["text"])

            rl = rb["right_label"]
            if rl["show"] and rl["text"]:
                f = QFont(font_family)
                f.setPixelSize(int(rl["font_size"]))
                f.setBold(False)
                _draw_rotated_text(painter, QRectF(rl["x"], rl["y"], rl["w"], rl["h"]), rl["text"], f, QColor("#0F172A"), -90.0)

    return layout


def render_to_qimage(mode: str, st: Dict[str, Any], cache: ImageCache, scale: float = 3.0) -> QImage:
    layout = compute_layout(mode, st)
    w = max(1, int(round(layout["width"] * scale)))
    h = max(1, int(round(layout["height"] * scale)))
    img = QImage(w, h, QImage.Format.Format_ARGB32)
    img.fill(QColor("#FFFFFF"))
    painter = QPainter(img)
    painter.scale(scale, scale)
    render_figure(painter, mode, st, cache, show_placeholders=False)
    painter.end()
    return img
