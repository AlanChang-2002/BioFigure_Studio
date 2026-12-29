"""Zero-dependency pure-Python OOXML (.pptx) exporter for editable Office objects."""
from __future__ import annotations

import os
import zipfile
from html import escape
from typing import Any, Dict, List, Tuple

from PyQt6.QtCore import QBuffer, QIODevice, QRectF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter

from .renderer import compute_layout, load_qimage

# 16:9 widescreen slide in EMU (13.333 in x 7.5 in)
SLIDE_W = 12192000
SLIDE_H = 6858000
MARGIN = 360000  # ~0.39 inch


def _hex(color_str: str, fallback: str = "0F172A") -> str:
    c = (color_str or "").strip().lstrip("#")
    if len(c) == 6:
        return c.upper()
    return fallback


def _image_to_png_bytes(path: str, target_w_px: int, target_h_px: int, cover: bool) -> Tuple[bytes, int, int]:
    """Convert any image to crisp PNG bytes with EXIF orientation applied."""
    img = load_qimage(path)
    if img.isNull():
        return b"", 0, 0
    if cover:
        iw, ih = img.width(), img.height()
        src_r = iw / ih
        dst_r = target_w_px / max(1, target_h_px)
        if src_r > dst_r:
            cw = int(round(ih * dst_r))
            x0 = max(0, (iw - cw) // 2)
            img = img.copy(x0, 0, cw, ih)
        else:
            ch = int(round(iw / dst_r))
            y0 = max(0, (ih - ch) // 2)
            img = img.copy(0, y0, iw, ch)
    out_w, out_h = img.width(), img.height()
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data()), out_w, out_h


def _textbox_xml(
    sp_id: int,
    name: str,
    x: int,
    y: int,
    cx: int,
    cy: int,
    text: str,
    font_family: str,
    font_pt: float,
    color_hex: str = "0F172A",
    bold: bool = False,
    align: str = "ctr",
    rot: int = 0,
    fill_hex: str = "",
    border_hex: str = "",
) -> str:
    # Normalize OOXML rotation to [0, 21600000) so -90 deg (-5400000) becomes 16200000
    rot_norm = rot % 21600000 if rot else 0
    if rot_norm in (5400000, 16200000):
        mid_x = x + cx // 2
        mid_y = y + cy // 2
        cx, cy = cy, cx
        x = mid_x - cx // 2
        y = mid_y - cy // 2

    rot_attr = f' rot="{rot_norm}"' if rot_norm else ""
    fill_xml = f'<a:solidFill><a:srgbClr val="{fill_hex}"/></a:solidFill>' if fill_hex else "<a:noFill/>"
    ln_xml = (
        f'<a:ln w="9525"><a:solidFill><a:srgbClr val="{border_hex}"/></a:solidFill></a:ln>'
        if border_hex
        else "<a:ln><a:noFill/></a:ln>"
    )
    sz = max(600, int(round(font_pt * 100)))
    b_attr = ' b="1"' if bold else ' b="0"'
    t_escaped = escape(text)

    return f"""
    <p:sp>
      <p:nvSpPr>
        <p:cNvPr id="{sp_id}" name="{escape(name)}"/>
        <p:cNvSpPr txBox="1"/>
        <p:nvPr/>
      </p:nvSpPr>
      <p:spPr>
        <a:xfrm{rot_attr}>
          <a:off x="{x}" y="{y}"/>
          <a:ext cx="{max(1, cx)}" cy="{max(1, cy)}"/>
        </a:xfrm>
        <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
        {fill_xml}
        {ln_xml}
      </p:spPr>
      <p:txBody>
        <a:bodyPr wrap="square" lIns="18000" tIns="18000" rIns="18000" bIns="18000" anchor="ctr">
          <a:normAutofit/>
        </a:bodyPr>
        <a:lstStyle/>
        <a:p>
          <a:pPr algn="{align}"/>
          <a:r>
            <a:rPr lang="en-US" sz="{sz}"{b_attr} dirty="0">
              <a:solidFill><a:srgbClr val="{color_hex}"/></a:solidFill>
              <a:latin typeface="{escape(font_family)}"/>
              <a:ea typeface="{escape(font_family)}"/>
            </a:rPr>
            <a:t>{t_escaped}</a:t>
          </a:r>
        </a:p>
      </p:txBody>
    </p:sp>"""


def _rect_xml(sp_id: int, name: str, x: int, y: int, cx: int, cy: int, fill_hex: str, border_hex: str = "") -> str:
    ln_xml = (
        f'<a:ln w="9525"><a:solidFill><a:srgbClr val="{border_hex}"/></a:solidFill></a:ln>'
        if border_hex
        else "<a:ln><a:noFill/></a:ln>"
    )
    return f"""
    <p:sp>
      <p:nvSpPr>
        <p:cNvPr id="{sp_id}" name="{escape(name)}"/>
        <p:cNvSpPr/>
        <p:nvPr/>
      </p:nvSpPr>
      <p:spPr>
        <a:xfrm>
          <a:off x="{x}" y="{y}"/>
          <a:ext cx="{max(1, cx)}" cy="{max(1, cy)}"/>
        </a:xfrm>
        <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
        <a:solidFill><a:srgbClr val="{fill_hex}"/></a:solidFill>
        {ln_xml}
      </p:spPr>
    </p:sp>"""


def _line_xml(
    sp_id: int,
    name: str,
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    width_emu: int,
    color_hex: str = "0F172A",
    arrow_end: bool = False,
) -> str:
    x = min(x1, x2)
    y = min(y1, y2)
    cx = abs(x2 - x1)
    cy = abs(y2 - y1)
    flip_h = ' flipH="1"' if x2 < x1 else ""
    flip_v = ' flipV="1"' if y2 < y1 else ""
    tail = '<a:tailEnd type="triangle" w="med" len="med"/>' if arrow_end else ""
    return f"""
    <p:cxnSp>
      <p:nvCxnSpPr>
        <p:cNvPr id="{sp_id}" name="{escape(name)}"/>
        <p:cNvCxnSpPr/>
        <p:nvPr/>
      </p:nvCxnSpPr>
      <p:spPr>
        <a:xfrm{flip_h}{flip_v}>
          <a:off x="{x}" y="{y}"/>
          <a:ext cx="{cx}" cy="{cy}"/>
        </a:xfrm>
        <a:prstGeom prst="line"><a:avLst/></a:prstGeom>
        <a:ln w="{max(9525, width_emu)}">
          <a:solidFill><a:srgbClr val="{color_hex}"/></a:solidFill>
          {tail}
        </a:ln>
      </p:spPr>
    </p:cxnSp>"""


def _pic_xml(sp_id: int, name: str, rel_id: str, x: int, y: int, cx: int, cy: int) -> str:
    return f"""
    <p:pic>
      <p:nvPicPr>
        <p:cNvPr id="{sp_id}" name="{escape(name)}"/>
        <p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>
        <p:nvPr/>
      </p:nvPicPr>
      <p:blipFill>
        <a:blip r:embed="{rel_id}"/>
        <a:stretch><a:fillRect/></a:stretch>
      </p:blipFill>
      <p:spPr>
        <a:xfrm>
          <a:off x="{x}" y="{y}"/>
          <a:ext cx="{max(1, cx)}" cy="{max(1, cy)}"/>
        </a:xfrm>
        <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
      </p:spPr>
    </p:pic>"""


def export_editable_pptx(mode: str, st: Dict[str, Any], out_path: str) -> None:
    """Export figure to a native, fully editable PowerPoint (.pptx) file."""
    layout = compute_layout(mode, st)
    lw = layout["width"]
    lh = layout["height"]

    avail_w = SLIDE_W - 2 * MARGIN
    avail_h = SLIDE_H - 2 * MARGIN
    scale = min(avail_w / max(1.0, lw), avail_h / max(1.0, lh))
    ox = int(round((SLIDE_W - lw * scale) / 2.0))
    oy = int(round((SLIDE_H - lh * scale) / 2.0))

    def sx(v: float) -> int:
        return ox + int(round(v * scale))

    def sy(v: float) -> int:
        return oy + int(round(v * scale))

    def slen(v: float) -> int:
        return int(round(v * scale))

    # Convert layout pixel font size to PowerPoint points (1 pt = 12700 EMU)
    def spt(px: float) -> float:
        return max(6.0, (px * scale) / 12700.0 * 0.92)

    shapes: List[str] = []
    media_files: List[Tuple[str, bytes]] = []
    slide_rels: List[Tuple[str, str, str]] = [
        ("rId1", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout", "../slideLayouts/slideLayout1.xml")
    ]
    next_id = 2
    next_rel = 2
    font_family = st.get("font_family", "Arial")
    images = st.get("images", {})

    # 1. Cells (images or clean placeholder frames)
    for cell in layout["cells"]:
        key = cell["key"]
        img_path = images.get(key, "")
        cx, cy = slen(cell["w"]), slen(cell["h"])
        x, y = sx(cell["x"]), sy(cell["y"])
        if img_path and os.path.isfile(img_path):
            png_bytes, iw, ih = _image_to_png_bytes(
                img_path, int(cell["w"]), int(cell["h"]), cover=(mode == "fluorescence")
            )
            if png_bytes:
                rid = f"rId{next_rel}"
                next_rel += 1
                fname = f"image{len(media_files) + 1}.png"
                media_files.append((fname, png_bytes))
                slide_rels.append((
                    rid,
                    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
                    f"../media/{fname}",
                ))
                # For Flow Cytometry (contain), compute exact post-EXIF sub-rect to avoid stretching
                px, py, pcx, pcy = x, y, cx, cy
                if mode == "flow" and iw > 0 and ih > 0:
                    k = min(cx / max(1, iw), cy / max(1, ih))
                    pcx, pcy = int(round(iw * k)), int(round(ih * k))
                    px = x + (cx - pcx) // 2
                    py = y + (cy - pcy) // 2
                shapes.append(_pic_xml(next_id, f"Image_{cell['r']}_{cell['c']}", rid, px, py, pcx, pcy))
                next_id += 1
                continue
        # Empty slot frame so user can still see & replace in PowerPoint
        fill_c = "F1F5F9" if mode == "flow" else "1E293B"
        shapes.append(_rect_xml(next_id, f"Slot_{cell['r']}_{cell['c']}", x, y, cx, cy, fill_c, "CBD5E1"))
        next_id += 1

    # 2. Column headers
    for ch in layout["col_headers"]:
        if ch["text"]:
            shapes.append(_textbox_xml(
                next_id, f"ColHeader_{ch['c']}",
                sx(ch["x"]), sy(ch["y"]), slen(ch["w"]), slen(ch["h"]),
                ch["text"], font_family, spt(ch["font_size"]),
                _hex(ch["color"]), ch["bold"], "ctr",
            ))
            next_id += 1

    if mode == "fluorescence":
        pl = layout.get("panel_letter")
        if pl and pl["text"]:
            shapes.append(_textbox_xml(
                next_id, "PanelLetter",
                sx(pl["x"]), sy(pl["y"]), slen(pl["w"]), slen(pl["h"]),
                pl["text"], font_family, spt(pl["font_size"]), "0F172A", True, "l",
            ))
            next_id += 1

        for rl in layout["row_labels"]:
            if not (rl["text"] or "").strip() and not rl["boxed"]:
                continue
            shapes.append(_textbox_xml(
                next_id, f"RowLabel_{rl['r']}",
                sx(rl["x"]), sy(rl["y"]), slen(rl["w"]), slen(rl["h"]),
                rl["text"], font_family, spt(rl["font_size"]),
                _hex(rl["color"]), rl["bold"], "ctr",
                rot=16200000,
                fill_hex="D1D5DB" if rl["boxed"] else "",
                border_hex="9CA3AF" if rl["boxed"] else "",
            ))
            next_id += 1

        for idx, sb in enumerate(layout["scale_bars"]):
            shapes.append(_rect_xml(
                next_id, f"ScaleBar_{idx}",
                sx(sb["bar_x"]), sy(sb["bar_y"]), slen(sb["bar_w"]), slen(sb["bar_h"]),
                "FFFFFF",
            ))
            next_id += 1
            if sb["text"]:
                shapes.append(_textbox_xml(
                    next_id, f"ScaleText_{idx}",
                    sx(sb["text_x"]), sy(sb["text_y"]), slen(sb["text_w"]), slen(sb["text_h"]),
                    sb["text"], font_family, spt(sb["font_size"]), "FFFFFF", True, "ctr",
                ))
                next_id += 1
    else:
        for ql in layout["quad_labels"]:
            shapes.append(_textbox_xml(
                next_id, f"Quad_{ql['r']}_{ql['c']}_{ql['pos']}",
                sx(ql["x"]), sy(ql["y"]), slen(ql["w"]), slen(ql["h"]),
                ql["text"], font_family, spt(ql["font_size"]),
                _hex(ql["color"], "C81E1E"), True, "ctr",
            ))
            next_id += 1

        for rb in layout["row_blocks"]:
            pl = rb["panel_letter"]
            if pl["text"]:
                shapes.append(_textbox_xml(
                    next_id, f"Panel_{rb['r']}",
                    sx(pl["x"]), sy(pl["y"]), slen(pl["w"]), slen(pl["h"]),
                    pl["text"], font_family, spt(pl["font_size"]), "0F172A", True, "l",
                ))
                next_id += 1

            gt = rb["gating"]
            if gt["show"] and gt["text"]:
                shapes.append(_textbox_xml(
                    next_id, f"Gating_{rb['r']}",
                    sx(gt["x"]), sy(gt["y"]), slen(gt["w"]), slen(gt["h"]),
                    gt["text"], font_family, spt(gt["font_size"]), "0F172A", False, "l",
                ))
                next_id += 1
                shapes.append(_line_xml(
                    next_id, f"GatingLine_{rb['r']}",
                    sx(gt["line_x1"]), sy(gt["line_y"]), sx(gt["line_x2"]), sy(gt["line_y"]),
                    slen(1.2), "0F172A", False,
                ))
                next_id += 1

            ya = rb["y_arrow"]
            shapes.append(_line_xml(
                next_id, f"YArrow_{rb['r']}",
                sx(ya["x1"]), sy(ya["y1"]), sx(ya["x2"]), sy(ya["y2"]),
                slen(ya["width"]), "0F172A", True,
            ))
            next_id += 1

            xa = rb["x_arrow"]
            shapes.append(_line_xml(
                next_id, f"XArrow_{rb['r']}",
                sx(xa["x1"]), sy(xa["y1"]), sx(xa["x2"]), sy(xa["y2"]),
                slen(xa["width"]), "0F172A", True,
            ))
            next_id += 1

            yl = rb["y_label"]
            if yl["text"]:
                shapes.append(_textbox_xml(
                    next_id, f"YLabel_{rb['r']}",
                    sx(yl["x"]), sy(yl["y"]), slen(yl["w"]), slen(yl["h"]),
                    yl["text"], font_family, spt(yl["font_size"]), "0F172A", yl["bold"], "ctr",
                    rot=16200000,
                ))
                next_id += 1

            xl = rb["x_label"]
            if xl["text"]:
                shapes.append(_textbox_xml(
                    next_id, f"XLabel_{rb['r']}",
                    sx(xl["x"]), sy(xl["y"]), slen(xl["w"]), slen(xl["h"]),
                    xl["text"], font_family, spt(xl["font_size"]), "0F172A", xl["bold"],
                    "ctr" if xl["align"] == "center" else "l",
                ))
                next_id += 1

            rl = rb["right_label"]
            if rl["show"] and rl["text"]:
                shapes.append(_textbox_xml(
                    next_id, f"RightLabel_{rb['r']}",
                    sx(rl["x"]), sy(rl["y"]), slen(rl["w"]), slen(rl["h"]),
                    rl["text"], font_family, spt(rl["font_size"]), "0F172A", False, "ctr",
                    rot=16200000,
                ))
                next_id += 1

    # Assemble minimal valid OOXML package
    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
  <Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>
  <Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>
  <Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
  <Override PartName="/ppt/slides/slide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>
</Types>"""

    root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>
</Relationships>"""

    presentation_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
                xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
                xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>
  <p:sldIdLst><p:sldId id="256" r:id="rId2"/></p:sldIdLst>
  <p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}" type="screen16x9"/>
  <p:notesSz cx="6858000" cy="9144000"/>
</p:presentation>"""

    pres_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>
</Relationships>"""

    slide_master_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:bg><p:bgPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr/>
    </p:spTree>
  </p:cSld>
  <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
  <p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
</p:sldMaster>"""

    slide_master_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>
</Relationships>"""

    slide_layout_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">
  <p:cSld name="Blank">
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr/>
    </p:spTree>
  </p:cSld>
</p:sldLayout>"""

    slide_layout_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>
</Relationships>"""

    theme_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="BioFigureClean">
  <a:themeElements>
    <a:clrScheme name="BioFigureClean">
      <a:dk1><a:srgbClr val="0F172A"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>
      <a:dk2><a:srgbClr val="334155"/></a:dk2><a:lt2><a:srgbClr val="F8FAFC"/></a:lt2>
      <a:accent1><a:srgbClr val="2563EB"/></a:accent1><a:accent2><a:srgbClr val="15803D"/></a:accent2>
      <a:accent3><a:srgbClr val="DC2626"/></a:accent3><a:accent4><a:srgbClr val="0F766E"/></a:accent4>
      <a:accent5><a:srgbClr val="7E22CE"/></a:accent5><a:accent6><a:srgbClr val="D97706"/></a:accent6>
      <a:hlink><a:srgbClr val="2563EB"/></a:hlink><a:folHlink><a:srgbClr val="6D28D9"/></a:folHlink>
    </a:clrScheme>
    <a:fontScheme name="Arial">
      <a:majorFont><a:latin typeface="Arial"/><a:ea typeface="Arial"/><a:cs typeface="Arial"/></a:majorFont>
      <a:minorFont><a:latin typeface="Arial"/><a:ea typeface="Arial"/><a:cs typeface="Arial"/></a:minorFont>
    </a:fontScheme>
    <a:fmtScheme name="BioFigureClean">
      <a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>
      <a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>
      <a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>
      <a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>
    </a:fmtScheme>
  </a:themeElements>
</a:theme>"""

    slide_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
       xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
       xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
      {"".join(shapes)}
    </p:spTree>
  </p:cSld>
</p:sld>"""

    rels_body = "\n".join(
        f'  <Relationship Id="{rid}" Type="{rtype}" Target="{target}"/>'
        for rid, rtype, target in slide_rels
    )
    slide_rels_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
{rels_body}
</Relationships>"""

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("ppt/presentation.xml", presentation_xml)
        zf.writestr("ppt/_rels/presentation.xml.rels", pres_rels)
        zf.writestr("ppt/slideMasters/slideMaster1.xml", slide_master_xml)
        zf.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", slide_master_rels)
        zf.writestr("ppt/slideLayouts/slideLayout1.xml", slide_layout_xml)
        zf.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", slide_layout_rels)
        zf.writestr("ppt/theme/theme1.xml", theme_xml)
        zf.writestr("ppt/slides/slide1.xml", slide_xml)
        zf.writestr("ppt/slides/_rels/slide1.xml.rels", slide_rels_xml)
        for fname, data in media_files:
            zf.writestr(f"ppt/media/{fname}", data)
