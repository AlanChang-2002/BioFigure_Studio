#!/usr/bin/env python3
"""Render unified BioFigure Studio icon (PNG, ICO, ICNS) using PyQt6 QPainter."""
from __future__ import annotations

import os
import struct
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QGuiApplication,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QRadialGradient,
)


def render_icon(size: int = 1024) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    s = size / 1024.0
    p.scale(s, s)

    # Subtle outer drop shadow
    shadow_path = QPainterPath()
    shadow_path.addRoundedRect(QRectF(48, 56, 928, 928), 210, 210)
    p.fillPath(shadow_path, QColor(15, 23, 42, 32))

    # Clean white macOS squircle housing
    card_rect = QRectF(48, 44, 928, 928)
    card_path = QPainterPath()
    card_path.addRoundedRect(card_rect, 210, 210)
    bg_grad = QLinearGradient(0, 44, 0, 972)
    bg_grad.setColorAt(0.0, QColor("#FFFFFF"))
    bg_grad.setColorAt(1.0, QColor("#F1F5F9"))
    p.fillPath(card_path, QBrush(bg_grad))
    p.setPen(QPen(QColor("#CBD5E1"), 8))
    p.drawPath(card_path)

    # Inner dark scientific viewport split (left: fluorescence stack, right: flow contour plot)
    inner = QRectF(126, 122, 772, 772)
    inner_path = QPainterPath()
    inner_path.addRoundedRect(inner, 118, 118)
    p.save()
    p.setClipPath(inner_path)

    # Left half: 3 fluorescence channels (Blue, Green, Merge)
    left_w = 368
    ch_h = 244
    gap = 20
    ch_specs = [
        (122, "#0B1633", QColor(59, 130, 246), QColor(96, 165, 250)),
        (122 + ch_h + gap, "#071F14", QColor(34, 197, 94), QColor(74, 222, 128)),
        (122 + 2 * (ch_h + gap), "#081C24", QColor(20, 184, 166), QColor(56, 189, 248)),
    ]
    for y0, bg, c1, c2 in ch_specs:
        r = QRectF(126, y0, left_w, ch_h)
        p.fillRect(r, QColor(bg))
        # Glowing cell nuclei / signal blobs
        blobs = [(210, y0 + 85, 58), (315, y0 + 150, 72), (390, y0 + 78, 50), (240, y0 + 185, 44)]
        for bx, by, br in blobs:
            g = QRadialGradient(bx, by, br)
            c_in = QColor(c2)
            c_in.setAlpha(230)
            c_mid = QColor(c1)
            c_mid.setAlpha(140)
            c_out = QColor(c1)
            c_out.setAlpha(0)
            g.setColorAt(0.0, c_in)
            g.setColorAt(0.55, c_mid)
            g.setColorAt(1.0, c_out)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(g))
            p.drawEllipse(QPointF(bx, by), br, br)

    # White divider between fluorescence panels
    p.fillRect(QRectF(126, 122 + ch_h, left_w, gap), QColor("#FFFFFF"))
    p.fillRect(QRectF(126, 122 + 2 * ch_h + gap, left_w, gap), QColor("#FFFFFF"))
    # Vertical center divider
    p.fillRect(QRectF(126 + left_w, 122, 22, 772), QColor("#FFFFFF"))

    # Right half: Clean Flow Cytometry Contour Plot
    rx = 126 + left_w + 22
    rw = 772 - left_w - 22
    p.fillRect(QRectF(rx, 122, rw, 772), QColor("#0F172A"))

    # Subtle quadrant grid
    p.setPen(QPen(QColor(148, 163, 184, 70), 4, Qt.PenStyle.DashLine))
    q_mx = rx + rw * 0.50
    q_my = 122 + 772 * 0.48
    p.drawLine(QPointF(q_mx, 170), QPointF(q_mx, 810))
    p.drawLine(QPointF(rx + 42, q_my), QPointF(rx + rw - 32, q_my))

    # Flow density contour clusters (lower-left & upper-right)
    clusters = [
        (rx + rw * 0.34, 122 + 772 * 0.64, [(105, "#3B82F6", 90), (74, "#06B6D4", 140), (44, "#22C55E", 190), (20, "#FACC15", 230)]),
        (rx + rw * 0.68, 122 + 772 * 0.31, [(118, "#2563EB", 100), (86, "#14B8A6", 150), (56, "#22C55E", 200), (30, "#F59E0B", 235), (14, "#EF4444", 250)]),
    ]
    for cx, cy, rings in clusters:
        for rad, col, alpha in rings:
            c = QColor(col)
            c.setAlpha(alpha)
            p.setPen(QPen(c, 5))
            c_fill = QColor(col)
            c_fill.setAlpha(alpha // 2)
            p.setBrush(QBrush(c_fill))
            p.drawEllipse(QPointF(cx, cy), rad * 0.92, rad * 1.12)

    # Crisp white L-shaped Flow Cytometry Axis Arrows
    ax_x = rx + 46
    ax_y = 816
    p.setPen(QPen(QColor("#FFFFFF"), 14, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(ax_x, ax_y), QPointF(ax_x, 210))
    p.drawLine(QPointF(ax_x, ax_y), QPointF(rx + rw - 44, ax_y))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#FFFFFF"))
    p.drawPolygon(QPolygonF([QPointF(ax_x, 184), QPointF(ax_x - 18, 224), QPointF(ax_x + 18, 224)]))
    p.drawPolygon(QPolygonF([QPointF(rx + rw - 20, ax_y), QPointF(rx + rw - 60, ax_y - 18), QPointF(rx + rw - 60, ax_y + 18)]))

    # Scale bar in bottom-left fluorescence panel
    p.fillRect(QRectF(362, 842, 98, 14), QColor("#FFFFFF"))

    p.restore()

    # Subtle inner border
    p.setPen(QPen(QColor("#E2E8F0"), 6))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(inner_path)

    p.end()
    return img


def _png_bytes(img: QImage, sz: int) -> bytes:
    scaled = img.scaled(sz, sz, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    scaled.save(buf, "PNG")
    return bytes(buf.data())


def write_ico(img: QImage, out_path: Path) -> None:
    sizes = [16, 32, 48, 64, 128, 256]
    entries = [(sz, _png_bytes(img, sz)) for sz in sizes]
    header = struct.pack("<HHH", 0, 1, len(entries))
    offset = 6 + 16 * len(entries)
    dir_bytes = b""
    img_bytes = b""
    for sz, data in entries:
        w = 0 if sz >= 256 else sz
        h = 0 if sz >= 256 else sz
        dir_bytes += struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
        img_bytes += data
    out_path.write_bytes(header + dir_bytes + img_bytes)


def write_icns(img: QImage, out_path: Path) -> None:
    chunks = [
        (b"icp4", 16),
        (b"icp5", 32),
        (b"icp6", 64),
        (b"ic07", 128),
        (b"ic08", 256),
        (b"ic09", 512),
        (b"ic10", 1024),
        (b"ic11", 32),
        (b"ic12", 64),
        (b"ic13", 256),
        (b"ic14", 512),
    ]
    body = b""
    for tag, sz in chunks:
        data = _png_bytes(img, sz)
        body += tag + struct.pack(">I", len(data) + 8) + data
    out_path.write_bytes(b"icns" + struct.pack(">I", len(body) + 8) + body)


def main() -> None:
    app = QGuiApplication([])
    base = Path(__file__).resolve().parent
    img = render_icon(1024)
    img.save(str(base / "icon.png"), "PNG")
    write_ico(img, base / "icon.ico")
    write_icns(img, base / "icon.icns")
    print("Generated icon.png, icon.ico, icon.icns successfully")


if __name__ == "__main__":
    main()
