"""Data models, neutral Group A/B/C/D presets, and persistent JSON memory."""
from __future__ import annotations

import copy
import json
import os
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from .i18n import DEFAULT_LANGUAGE, SUPPORTED_LANG_CODES, detect_system_language, tr

MEMORY_PATH = Path.home() / ".biofigure_studio_memory.json"

DEFAULT_CHANNEL_COLORS = [
    "#15803D",  # Green
    "#DC2626",  # Red
    "#1D4ED8",  # Blue
    "#0F766E",  # Teal
    "#7E22CE",  # Purple
    "#0F172A",  # Slate/Black
]


def _group_names(n: int) -> List[str]:
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return [f"Group {letters[i]}" if i < len(letters) else f"Group {i+1}" for i in range(n)]


def make_fluoro_state(preset: str = "standard_3x4") -> Dict[str, Any]:
    if preset == "standard_3x6":
        rows, cols = 3, 6
        col_labels = _group_names(cols)
        row_labels = ["Channel 1", "Channel 2", "Merge"]
        row_colors = ["#1D4ED8", "#15803D", "#0F766E"]
        label_style = "plain"
        scale_mode = "last_cell"
    elif preset == "boxed_3x5":
        rows, cols = 3, 5
        col_labels = _group_names(cols)
        row_labels = ["Merge", "Channel 1", "Channel 2"]
        row_colors = ["#0F766E", "#1D4ED8", "#15803D"]
        label_style = "boxed"
        scale_mode = "all_cells"
    elif preset == "dual_2x4":
        rows, cols = 2, 4
        col_labels = _group_names(cols)
        row_labels = ["Channel 1", "Merge"]
        row_colors = ["#15803D", "#0F766E"]
        label_style = "plain"
        scale_mode = "last_cell"
    else:  # standard_3x4
        rows, cols = 3, 4
        col_labels = _group_names(cols)
        row_labels = ["Channel 1", "Channel 2", "Merge"]
        row_colors = ["#15803D", "#DC2626", "#0F766E"]
        label_style = "plain"
        scale_mode = "last_cell"

    return {
        "preset": preset,
        "rows": rows,
        "cols": cols,
        "cell_w": 180,
        "cell_h": 180,
        "col_gap": 10,
        "row_gap": 10,
        "col_labels": col_labels,
        "row_labels": row_labels,
        "row_colors": row_colors,
        "label_style": label_style,  # "plain" | "boxed"
        "font_family": "Arial",
        "col_font_size": 16,
        "row_font_size": 16,
        "bold_labels": True,
        "panel_letter": "",
        "show_scale_bar": True,
        "scale_mode": scale_mode,  # "last_cell" | "all_cells" | "none"
        "scale_text": "100 μm",
        "scale_width_pct": 22,
        "images": {},  # "r,c" -> absolute file path
    }


def make_flow_state(preset: str = "bold_2x4") -> Dict[str, Any]:
    if preset == "journal_3x4":
        rows, cols = 3, 4
        col_labels = _group_names(cols)
        arrow_style = "thin"
        show_col_headers = True
        show_gating_header = True
        show_right_label = True
        row_configs = [
            {
                "panel_letter": "A",
                "gating_text": "Gated on Singlets / Live / Gate 1",
                "y_label": "Marker Y1",
                "x_label": "Marker X1",
                "right_label": "% of Parent",
            },
            {
                "panel_letter": "B",
                "gating_text": "Gated on Singlets / Live / Gate 2",
                "y_label": "Marker Y2",
                "x_label": "Marker X2",
                "right_label": "% of Parent",
            },
            {
                "panel_letter": "C",
                "gating_text": "Gated on Singlets / Live / Gate 3",
                "y_label": "Marker Y3",
                "x_label": "Marker X3",
                "right_label": "% of Parent",
            },
        ]
        show_quad_overlay = False
    elif preset == "bold_2x6":
        rows, cols = 2, 6
        col_labels = _group_names(cols)
        arrow_style = "bold"
        show_col_headers = True
        show_gating_header = False
        show_right_label = False
        row_configs = [
            {
                "panel_letter": "",
                "gating_text": "",
                "y_label": "Marker Y1",
                "x_label": "Marker X1",
                "right_label": "",
            },
            {
                "panel_letter": "",
                "gating_text": "",
                "y_label": "Marker Y2",
                "x_label": "Marker X2",
                "right_label": "",
            },
        ]
        show_quad_overlay = True
    else:  # bold_2x4
        rows, cols = 2, 4
        col_labels = _group_names(cols)
        arrow_style = "bold"
        show_col_headers = True
        show_gating_header = False
        show_right_label = False
        row_configs = [
            {
                "panel_letter": "",
                "gating_text": "",
                "y_label": "Marker Y1",
                "x_label": "Marker X1",
                "right_label": "",
            },
            {
                "panel_letter": "",
                "gating_text": "",
                "y_label": "Marker Y2",
                "x_label": "Marker X2",
                "right_label": "",
            },
        ]
        show_quad_overlay = True

    return {
        "preset": preset,
        "rows": rows,
        "cols": cols,
        "cell_w": 175,
        "cell_h": 175,
        "col_gap": 14,
        "row_gap": 34,
        "col_labels": col_labels,
        "row_configs": row_configs,
        "arrow_style": arrow_style,  # "bold" | "thin"
        "show_col_headers": show_col_headers,
        "show_gating_header": show_gating_header,
        "show_right_label": show_right_label,
        "font_family": "Arial",
        "col_font_size": 16,
        "axis_font_size": 15,
        "gating_font_size": 13,
        "col_header_color": "#0F172A",
        "show_quad_overlay": show_quad_overlay,
        "quad_color": "#C81E1E",
        "quad_font_size": 16,
        "quad_values": {},  # "r,c" -> {"ul": "", "ur": "", "ll": "", "lr": ""}
        "images": {},  # "r,c" -> absolute file path
    }


def normalize_fluoro_state(st: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(st, dict):
        st = {}
    defaults = make_fluoro_state(str(st.get("preset", "standard_3x4")))
    for k, v in defaults.items():
        if k not in st or st[k] is None:
            st[k] = copy.deepcopy(v)

    rows = max(1, min(8, int(st.get("rows", 3))))
    cols = max(1, min(12, int(st.get("cols", 4))))
    st["rows"] = rows
    st["cols"] = cols

    col_labels = list(st.get("col_labels", []))
    default_cols = _group_names(cols)
    while len(col_labels) < cols:
        col_labels.append(default_cols[len(col_labels)])
    st["col_labels"] = col_labels[:cols]

    row_labels = list(st.get("row_labels", []))
    while len(row_labels) < rows:
        idx = len(row_labels)
        row_labels.append("Merge" if idx == rows - 1 and rows > 1 else f"Channel {idx + 1}")
    st["row_labels"] = row_labels[:rows]

    row_colors = list(st.get("row_colors", []))
    while len(row_colors) < rows:
        row_colors.append(DEFAULT_CHANNEL_COLORS[len(row_colors) % len(DEFAULT_CHANNEL_COLORS)])
    st["row_colors"] = row_colors[:rows]

    if not isinstance(st.get("images"), dict):
        st["images"] = {}
    return st


def normalize_flow_state(st: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(st, dict):
        st = {}
    defaults = make_flow_state(str(st.get("preset", "bold_2x4")))
    for k, v in defaults.items():
        if k not in st or st[k] is None:
            st[k] = copy.deepcopy(v)

    rows = max(1, min(6, int(st.get("rows", 2))))
    cols = max(1, min(10, int(st.get("cols", 4))))
    st["rows"] = rows
    st["cols"] = cols

    col_labels = list(st.get("col_labels", []))
    default_cols = _group_names(cols)
    while len(col_labels) < cols:
        col_labels.append(default_cols[len(col_labels)])
    st["col_labels"] = col_labels[:cols]

    raw_configs = list(st.get("row_configs", []))
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    normalized_configs: List[Dict[str, Any]] = []
    for idx in range(rows):
        base_cfg = {
            "panel_letter": letters[idx] if (st.get("show_gating_header") and idx < len(letters)) else "",
            "gating_text": f"Gated on Singlets / Live / Gate {idx + 1}",
            "y_label": f"Marker Y{idx + 1}",
            "x_label": f"Marker X{idx + 1}",
            "right_label": "% of Parent",
        }
        if idx < len(raw_configs) and isinstance(raw_configs[idx], dict):
            merged = dict(base_cfg)
            for key in base_cfg:
                if key in raw_configs[idx] and raw_configs[idx][key] is not None:
                    merged[key] = raw_configs[idx][key]
            normalized_configs.append(merged)
        else:
            normalized_configs.append(base_cfg)
    st["row_configs"] = normalized_configs

    if not isinstance(st.get("quad_values"), dict):
        st["quad_values"] = {}
    if not isinstance(st.get("images"), dict):
        st["images"] = {}
    return st


def new_project(name: str, mode: str = "fluorescence", preset: Optional[str] = None) -> Dict[str, Any]:
    now = time.strftime("%Y-%m-%d %H:%M")
    return {
        "id": uuid.uuid4().hex[:10],
        "name": name,
        "mode": mode,
        "updated_at": now,
        "fluorescence": make_fluoro_state(preset if (mode == "fluorescence" and preset) else "standard_3x4"),
        "flow": make_flow_state(preset if (mode == "flow" and preset) else "bold_2x4"),
    }


def default_memory(lang: Optional[str] = None) -> Dict[str, Any]:
    resolved_lang = lang if lang in SUPPORTED_LANG_CODES else detect_system_language()
    p1 = new_project(tr("default_proj_fluoro", resolved_lang), "fluorescence", "standard_3x4")
    p2 = new_project(tr("default_proj_flow", resolved_lang), "flow", "bold_2x4")
    return {
        "version": 2,
        "language": resolved_lang,
        "active_project_id": p1["id"],
        "projects": [p1, p2],
    }


class ProjectStore:
    """Persistent project memory backed by JSON."""

    def __init__(self, path: Optional[Path] = None):
        self.path = path if path is not None else MEMORY_PATH
        self.data: Dict[str, Any] = self._load()

    def _load(self) -> Dict[str, Any]:
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict) and raw.get("projects"):
                    for p in raw["projects"]:
                        p["fluorescence"] = normalize_fluoro_state(p.get("fluorescence", make_fluoro_state()))
                        p["flow"] = normalize_flow_state(p.get("flow", make_flow_state()))
                    if raw.get("language") not in SUPPORTED_LANG_CODES:
                        raw["language"] = DEFAULT_LANGUAGE
                    return raw
            except Exception:
                pass
        return default_memory()

    def get_language(self) -> str:
        lang = self.data.get("language", DEFAULT_LANGUAGE)
        return lang if lang in SUPPORTED_LANG_CODES else DEFAULT_LANGUAGE

    def set_language(self, lang: str) -> None:
        if lang in SUPPORTED_LANG_CODES:
            self.data["language"] = lang
            self.save()

    def save(self) -> str:
        ts = time.strftime("%H:%M:%S")
        proj = self.active_project()
        if proj:
            proj["updated_at"] = time.strftime("%Y-%m-%d %H:%M")
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)
        return ts

    @property
    def projects(self) -> List[Dict[str, Any]]:
        return self.data["projects"]

    def active_project(self) -> Dict[str, Any]:
        aid = self.data.get("active_project_id")
        for p in self.projects:
            if p["id"] == aid:
                return p
        self.data["active_project_id"] = self.projects[0]["id"]
        return self.projects[0]

    def set_active(self, project_id: str) -> Dict[str, Any]:
        self.data["active_project_id"] = project_id
        return self.active_project()

    def add_project(self, name: str, mode: str) -> Dict[str, Any]:
        p = new_project(name, mode)
        self.projects.append(p)
        self.data["active_project_id"] = p["id"]
        self.save()
        return p

    def duplicate_active(self, copy_suffix: Optional[str] = None) -> Dict[str, Any]:
        src = copy.deepcopy(self.active_project())
        suffix = copy_suffix or tr("copy_suffix", self.get_language())
        src["id"] = uuid.uuid4().hex[:10]
        src["name"] = f"{src['name']} {suffix}"
        src["updated_at"] = time.strftime("%Y-%m-%d %H:%M")
        self.projects.append(src)
        self.data["active_project_id"] = src["id"]
        self.save()
        return src

    def rename_active(self, new_name: str) -> None:
        self.active_project()["name"] = new_name.strip() or self.active_project()["name"]
        self.save()

    def delete_active(self) -> bool:
        if len(self.projects) <= 1:
            return False
        aid = self.data["active_project_id"]
        self.data["projects"] = [p for p in self.projects if p["id"] != aid]
        self.data["active_project_id"] = self.projects[0]["id"]
        self.save()
        return True

    def export_project(self, target_path: str) -> None:
        Path(target_path).write_text(
            json.dumps(self.active_project(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def import_project(self, src_path: str) -> Dict[str, Any]:
        raw = json.loads(Path(src_path).read_text(encoding="utf-8"))
        raw["id"] = uuid.uuid4().hex[:10]
        raw["fluorescence"] = normalize_fluoro_state(raw.get("fluorescence", make_fluoro_state()))
        raw["flow"] = normalize_flow_state(raw.get("flow", make_flow_state()))
        self.projects.append(raw)
        self.data["active_project_id"] = raw["id"]
        self.save()
        return raw
