"""Data models, neutral Group A/B/C/D presets, portable .bpproj bundles, and resilient JSON memory."""
from __future__ import annotations

import base64
import contextlib
import copy
import hashlib
import json
import os
import re
import shutil
import time
import uuid
import zipfile
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Set, Tuple

from .i18n import DEFAULT_LANGUAGE, SUPPORTED_LANG_CODES, detect_system_language, tr

MEMORY_PATH = Path.home() / ".biopanel_studio_memory.json"
LEGACY_MEMORY_PATH = Path.home() / ".biofigure_studio_memory.json"

VALID_MODES = {"fluorescence", "flow"}

MAX_PROJ_UNCOMPRESSED_BYTES = 512 * 1024 * 1024  # 512 MB total extracted assets cap
MAX_PROJ_JSON_BYTES = 16 * 1024 * 1024           # 16 MB project.json cap
MAX_PROJ_FILES = 256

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


def _safe_int(val: Any, default: int, lo: int, hi: int) -> int:
    try:
        if isinstance(val, bool):
            return default
        parsed = int(round(float(val)))
        return max(lo, min(hi, parsed))
    except (TypeError, ValueError, OverflowError):
        return default


def _safe_asset_name(name: str, fallback: str = "image.png") -> str:
    base = os.path.basename(name or "").strip()
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", base)
    cleaned = cleaned.strip(" .")
    return cleaned or fallback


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


def normalize_fluoro_state(st: Any) -> Dict[str, Any]:
    if not isinstance(st, dict):
        st = {}
    defaults = make_fluoro_state(str(st.get("preset", "standard_3x4")))
    for k, v in defaults.items():
        if k not in st or st[k] is None:
            st[k] = copy.deepcopy(v)

    rows = _safe_int(st.get("rows"), defaults["rows"], 1, 8)
    cols = _safe_int(st.get("cols"), defaults["cols"], 1, 12)
    st["rows"] = rows
    st["cols"] = cols
    st["cell_w"] = _safe_int(st.get("cell_w"), defaults["cell_w"], 60, 600)
    st["cell_h"] = _safe_int(st.get("cell_h"), defaults["cell_h"], 60, 600)
    st["col_gap"] = _safe_int(st.get("col_gap"), defaults["col_gap"], 0, 120)
    st["row_gap"] = _safe_int(st.get("row_gap"), defaults["row_gap"], 0, 120)
    st["col_font_size"] = _safe_int(st.get("col_font_size"), defaults["col_font_size"], 8, 48)
    st["row_font_size"] = _safe_int(st.get("row_font_size"), defaults["row_font_size"], 8, 48)
    st["scale_width_pct"] = _safe_int(st.get("scale_width_pct"), defaults["scale_width_pct"], 5, 60)

    raw_col_labels = st.get("col_labels")
    col_labels = [str(x) for x in raw_col_labels] if isinstance(raw_col_labels, list) else []
    default_cols = _group_names(cols)
    while len(col_labels) < cols:
        col_labels.append(default_cols[len(col_labels)])
    st["col_labels"] = col_labels[:cols]

    raw_row_labels = st.get("row_labels")
    row_labels = [str(x) for x in raw_row_labels] if isinstance(raw_row_labels, list) else []
    while len(row_labels) < rows:
        idx = len(row_labels)
        row_labels.append("Merge" if idx == rows - 1 and rows > 1 else f"Channel {idx + 1}")
    st["row_labels"] = row_labels[:rows]

    raw_row_colors = st.get("row_colors")
    row_colors = [str(x) for x in raw_row_colors] if isinstance(raw_row_colors, list) else []
    while len(row_colors) < rows:
        row_colors.append(DEFAULT_CHANNEL_COLORS[len(row_colors) % len(DEFAULT_CHANNEL_COLORS)])
    st["row_colors"] = row_colors[:rows]

    if st.get("label_style") not in ("plain", "boxed"):
        st["label_style"] = defaults["label_style"]
    if st.get("scale_mode") not in ("last_cell", "all_cells", "none"):
        st["scale_mode"] = defaults["scale_mode"]

    if not isinstance(st.get("images"), dict):
        st["images"] = {}
    else:
        st["images"] = {
            str(k): str(v) for k, v in st["images"].items() if isinstance(k, str) and isinstance(v, str)
        }
    return st


def normalize_flow_state(st: Any) -> Dict[str, Any]:
    if not isinstance(st, dict):
        st = {}
    defaults = make_flow_state(str(st.get("preset", "bold_2x4")))
    for k, v in defaults.items():
        if k not in st or st[k] is None:
            st[k] = copy.deepcopy(v)

    rows = _safe_int(st.get("rows"), defaults["rows"], 1, 6)
    cols = _safe_int(st.get("cols"), defaults["cols"], 1, 10)
    st["rows"] = rows
    st["cols"] = cols
    st["cell_w"] = _safe_int(st.get("cell_w"), defaults["cell_w"], 60, 600)
    st["cell_h"] = _safe_int(st.get("cell_h"), defaults["cell_h"], 60, 600)
    st["col_gap"] = _safe_int(st.get("col_gap"), defaults["col_gap"], 0, 120)
    st["row_gap"] = _safe_int(st.get("row_gap"), defaults["row_gap"], 0, 120)
    st["col_font_size"] = _safe_int(st.get("col_font_size"), defaults["col_font_size"], 8, 48)
    st["axis_font_size"] = _safe_int(st.get("axis_font_size"), defaults["axis_font_size"], 8, 48)
    st["gating_font_size"] = _safe_int(st.get("gating_font_size"), defaults["gating_font_size"], 8, 48)
    st["quad_font_size"] = _safe_int(st.get("quad_font_size"), defaults["quad_font_size"], 8, 48)

    raw_col_labels = st.get("col_labels")
    col_labels = [str(x) for x in raw_col_labels] if isinstance(raw_col_labels, list) else []
    default_cols = _group_names(cols)
    while len(col_labels) < cols:
        col_labels.append(default_cols[len(col_labels)])
    st["col_labels"] = col_labels[:cols]

    raw_configs = st.get("row_configs")
    if not isinstance(raw_configs, list):
        raw_configs = []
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
                    merged[key] = str(raw_configs[idx][key])
            normalized_configs.append(merged)
        else:
            normalized_configs.append(base_cfg)
    st["row_configs"] = normalized_configs

    if st.get("arrow_style") not in ("bold", "thin"):
        st["arrow_style"] = defaults["arrow_style"]

    if not isinstance(st.get("quad_values"), dict):
        st["quad_values"] = {}
    else:
        clean_quads: Dict[str, Dict[str, str]] = {}
        for k, v in st["quad_values"].items():
            if isinstance(k, str) and isinstance(v, dict):
                clean_quads[k] = {
                    pos: str(v.get(pos, "")) for pos in ("ul", "ur", "ll", "lr")
                }
        st["quad_values"] = clean_quads

    if not isinstance(st.get("images"), dict):
        st["images"] = {}
    else:
        st["images"] = {
            str(k): str(v) for k, v in st["images"].items() if isinstance(k, str) and isinstance(v, str)
        }
    return st


def validate_and_normalize_project(
    raw: Any,
    strict: bool = True,
    fallback_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Validate and normalize a project dictionary.

    In strict mode (used for .bpproj/.bfproj import), raises ValueError if required fields
    such as 'name' or valid project structure are missing or malformed.
    """
    if not isinstance(raw, dict):
        raise ValueError("Project file must contain a JSON object")

    raw_name = raw.get("name")
    if isinstance(raw_name, str) and raw_name.strip():
        name = raw_name.strip()
    elif strict:
        raise ValueError("Missing or empty required field: 'name'")
    else:
        name = fallback_name or "Recovered Project"

    raw_mode = raw.get("mode")
    has_fluoro = "fluorescence" in raw
    has_flow = "flow" in raw

    if strict:
        if raw_mode is not None and raw_mode not in VALID_MODES:
            raise ValueError(f"Invalid project mode: {raw_mode!r}")
        if has_fluoro and not isinstance(raw["fluorescence"], dict):
            raise ValueError("Invalid 'fluorescence' state: expected object")
        if has_flow and not isinstance(raw["flow"], dict):
            raise ValueError("Invalid 'flow' state: expected object")
        if raw_mode is None and not has_fluoro and not has_flow:
            raise ValueError("Missing project state ('mode', 'fluorescence', or 'flow')")

    mode = raw_mode if raw_mode in VALID_MODES else "fluorescence"
    raw_id = raw.get("id")
    pid = raw_id.strip() if isinstance(raw_id, str) and raw_id.strip() else uuid.uuid4().hex[:10]
    raw_updated = raw.get("updated_at")
    updated_at = (
        raw_updated.strip()
        if isinstance(raw_updated, str) and raw_updated.strip()
        else time.strftime("%Y-%m-%d %H:%M")
    )

    fluoro_raw = copy.deepcopy(raw["fluorescence"]) if isinstance(raw.get("fluorescence"), dict) else make_fluoro_state()
    flow_raw = copy.deepcopy(raw["flow"]) if isinstance(raw.get("flow"), dict) else make_flow_state()

    return {
        "id": pid,
        "name": name,
        "mode": mode,
        "updated_at": updated_at,
        "fluorescence": normalize_fluoro_state(fluoro_raw),
        "flow": normalize_flow_state(flow_raw),
    }


def has_custom_preset_content(mode: str, st: Dict[str, Any]) -> bool:
    """Return True if the state has user-customized labels, colors, or quadrant values."""
    preset = str(st.get("preset", "standard_3x4" if mode == "fluorescence" else "bold_2x4"))
    if mode == "fluorescence":
        base = normalize_fluoro_state(make_fluoro_state(preset))
        base["rows"] = int(st.get("rows", base["rows"]))
        base["cols"] = int(st.get("cols", base["cols"]))
        base = normalize_fluoro_state(base)
        if st.get("col_labels") != base["col_labels"]:
            return True
        if st.get("row_labels") != base["row_labels"]:
            return True
        if st.get("row_colors") != base["row_colors"]:
            return True
        if (st.get("panel_letter") or "").strip():
            return True
        if st.get("scale_text", base["scale_text"]) != base["scale_text"]:
            return True
        return False
    else:
        base = normalize_flow_state(make_flow_state(preset))
        base["rows"] = int(st.get("rows", base["rows"]))
        base["cols"] = int(st.get("cols", base["cols"]))
        base = normalize_flow_state(base)
        if st.get("col_labels") != base["col_labels"]:
            return True
        if st.get("row_configs") != base["row_configs"]:
            return True
        for qv in (st.get("quad_values") or {}).values():
            if isinstance(qv, dict) and any((v or "").strip() for v in qv.values()):
                return True
        return False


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


def _backup_corrupt_file(path: Path) -> Optional[Path]:
    """Copy a corrupted memory file to a timestamped .bak file before overwriting."""
    if not path.exists():
        return None
    stamp = time.strftime("%Y%m%d-%H%M%S")
    candidate = path.with_name(f"{path.name}.corrupt.{stamp}.bak")
    counter = 1
    while candidate.exists():
        candidate = path.with_name(f"{path.name}.corrupt.{stamp}_{counter}.bak")
        counter += 1
    try:
        shutil.copy2(path, candidate)
        return candidate
    except OSError:
        return None


@contextlib.contextmanager
def _file_lock(lock_path: Path) -> Iterator[None]:
    """Cross-platform advisory file lock for safe concurrent multi-window persistence."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fh = None
    locked = False
    try:
        fh = open(lock_path, "a+b")
        if os.name == "nt":
            import msvcrt  # type: ignore

            deadline = time.monotonic() + 2.0
            while True:
                try:
                    fh.seek(0)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                    locked = True
                    break
                except OSError:
                    if time.monotonic() >= deadline:
                        break
                    time.sleep(0.02)
        else:
            import fcntl

            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
            locked = True
        yield
    finally:
        if fh is not None:
            if locked:
                try:
                    if os.name == "nt":
                        import msvcrt  # type: ignore

                        fh.seek(0)
                        msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                    else:
                        import fcntl

                        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
                except OSError:
                    pass
            try:
                fh.close()
            except OSError:
                pass


def _project_fingerprint(proj: Dict[str, Any]) -> str:
    """Stable serialization of a project excluding updated_at for dirty detection."""
    stripped = {k: v for k, v in proj.items() if k != "updated_at"}
    return json.dumps(stripped, sort_keys=True, ensure_ascii=False)


class ProjectStore:
    """Persistent project memory backed by JSON with safe concurrent merge and portable .bpproj bundles."""

    def __init__(self, path: Optional[Path] = None):
        using_default = path is None
        self.path = path if path is not None else MEMORY_PATH
        self.assets_dir = self.path.parent / ".biopanel_studio_assets"
        if using_default and not self.path.exists() and LEGACY_MEMORY_PATH.exists():
            try:
                shutil.copy2(LEGACY_MEMORY_PATH, self.path)
            except OSError:
                pass
        self.recovery_backup_path: Optional[Path] = None
        self.last_import_missing: List[Dict[str, str]] = []
        self.last_save_merged_external: bool = False
        self.last_save_conflicts: List[str] = []
        self._deleted_ids: Set[str] = set()
        self._dirty_ids: Set[str] = set()
        self._lang_dirty: bool = False
        self._last_disk_sig: Optional[Tuple[int, int, str]] = None
        self._synced_fingerprints: Dict[str, str] = {}
        self.data: Dict[str, Any] = self._load()
        self._capture_synced_state()

    def _disk_signature(self) -> Optional[Tuple[int, int, str]]:
        try:
            st = self.path.stat()
            digest = hashlib.sha256(self.path.read_bytes()).hexdigest()
            return (st.st_mtime_ns, st.st_size, digest)
        except OSError:
            return None

    def _capture_synced_state(self) -> None:
        self._last_disk_sig = self._disk_signature()
        self._synced_fingerprints = {
            p["id"]: _project_fingerprint(p) for p in self.data.get("projects", [])
        }
        self._deleted_ids.clear()
        self._dirty_ids.clear()
        self._lang_dirty = False

    def _sanitize_memory_dict(self, raw: Any) -> Tuple[Optional[Dict[str, Any]], bool]:
        """Return (sanitized_memory, had_corruption). Returns (None, True) if unrecoverable."""
        if not isinstance(raw, dict):
            return None, True
        raw_projects = raw.get("projects")
        if not isinstance(raw_projects, list) or not raw_projects:
            return None, True

        had_corruption = False
        cleaned_projects: List[Dict[str, Any]] = []
        seen_ids: Set[str] = set()
        for idx, p in enumerate(raw_projects):
            if not isinstance(p, dict):
                had_corruption = True
                continue
            if not isinstance(p.get("name"), str) or not p.get("name", "").strip():
                had_corruption = True
            if p.get("mode") not in VALID_MODES:
                had_corruption = True
            try:
                norm = validate_and_normalize_project(
                    p, strict=False, fallback_name=f"Recovered Project {idx + 1}"
                )
            except Exception:
                had_corruption = True
                continue
            while norm["id"] in seen_ids:
                norm["id"] = uuid.uuid4().hex[:10]
                had_corruption = True
            seen_ids.add(norm["id"])
            cleaned_projects.append(norm)

        if not cleaned_projects:
            return None, True

        lang = raw.get("language")
        if lang not in SUPPORTED_LANG_CODES:
            lang = DEFAULT_LANGUAGE

        active_id = raw.get("active_project_id")
        if active_id not in seen_ids:
            active_id = cleaned_projects[0]["id"]

        return {
            "version": 2,
            "language": lang,
            "active_project_id": active_id,
            "projects": cleaned_projects,
        }, had_corruption

    def _load(self) -> Dict[str, Any]:
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
            except Exception:
                self.recovery_backup_path = _backup_corrupt_file(self.path)
                return default_memory()

            sanitized, had_corruption = self._sanitize_memory_dict(raw)
            if sanitized is None:
                self.recovery_backup_path = _backup_corrupt_file(self.path)
                return default_memory()
            if had_corruption:
                self.recovery_backup_path = _backup_corrupt_file(self.path)
            return sanitized
        return default_memory()

    def get_language(self) -> str:
        lang = self.data.get("language", DEFAULT_LANGUAGE)
        return lang if lang in SUPPORTED_LANG_CODES else DEFAULT_LANGUAGE

    def set_language(self, lang: str) -> None:
        if lang in SUPPORTED_LANG_CODES:
            self.data["language"] = lang
            self._lang_dirty = True
            self.save()

    def mark_dirty(self, project_id: Optional[str] = None) -> None:
        pid = project_id or self.active_project()["id"]
        self._dirty_ids.add(pid)

    def _merge_with_disk_locked(self) -> bool:
        """Merge latest disk state into self.data while holding the lock. Returns True if external changes merged."""
        if not self.path.exists():
            return False
        cur_sig = self._disk_signature()
        if cur_sig is None or cur_sig == self._last_disk_sig:
            return False

        try:
            raw_disk = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return False
        disk_mem, _ = self._sanitize_memory_dict(raw_disk)
        if disk_mem is None:
            return False

        disk_projects = disk_mem["projects"]
        disk_by_id = {p["id"]: p for p in disk_projects}
        local_projects = self.data["projects"]
        local_by_id = {p["id"]: p for p in local_projects}

        # Identify which local projects were created or modified in this window
        locally_modified: Set[str] = set(self._dirty_ids)
        locally_created: Set[str] = set()
        for lp in local_projects:
            pid = lp["id"]
            if pid not in self._synced_fingerprints:
                locally_created.add(pid)
                locally_modified.add(pid)
            elif _project_fingerprint(lp) != self._synced_fingerprints[pid]:
                locally_modified.add(pid)

        merged: List[Dict[str, Any]] = []
        seen: Set[str] = set()
        conflict_copies: List[Dict[str, Any]] = []
        used_ids: Set[str] = {p["id"] for p in disk_projects} | {p["id"] for p in local_projects}
        active_id = self.data.get("active_project_id")

        # 1. Start from disk projects (preserves new projects & edits from other windows)
        for dp in disk_projects:
            pid = dp["id"]
            if pid in self._deleted_ids:
                continue
            if pid in local_by_id and pid in locally_modified:
                lp = local_by_id[pid]
                base_fp = self._synced_fingerprints.get(pid)
                disk_fp = _project_fingerprint(dp)
                local_fp = _project_fingerprint(lp)
                disk_changed = (base_fp is not None) and (disk_fp != base_fp)
                local_changed = (base_fp is None) or (local_fp != base_fp)
                if disk_changed and local_changed and disk_fp != local_fp:
                    # True same-project concurrent conflict: keep disk version AND preserve local edit as conflict copy
                    merged.append(dp)
                    conflict_proj = copy.deepcopy(lp)
                    new_cid = uuid.uuid4().hex[:10]
                    while new_cid in used_ids:
                        new_cid = uuid.uuid4().hex[:10]
                    used_ids.add(new_cid)
                    suffix = tr("conflict_copy_suffix", self.get_language())
                    conflict_proj["id"] = new_cid
                    conflict_proj["name"] = f"{conflict_proj['name']} {suffix}"
                    conflict_proj["updated_at"] = time.strftime("%Y-%m-%d %H:%M")
                    conflict_copies.append(conflict_proj)
                    self.last_save_conflicts.append(conflict_proj["name"])
                    if active_id == pid:
                        active_id = new_cid
                        self.data["active_project_id"] = new_cid
                elif local_changed:
                    merged.append(lp)
                else:
                    merged.append(dp)
            else:
                merged.append(dp)
            seen.add(pid)

        # 2. Append any conflict copies created above
        for cp in conflict_copies:
            merged.append(cp)
            seen.add(cp["id"])

        # 3. Append any projects created in this window (or actively selected local projects)
        for lp in local_projects:
            pid = lp["id"]
            if pid in seen or pid in self._deleted_ids:
                continue
            if pid in locally_created or pid in locally_modified or pid == active_id:
                merged.append(lp)
                seen.add(pid)

        if not merged:
            merged = list(local_projects)

        old_ids = [p["id"] for p in local_projects]
        new_ids = [p["id"] for p in merged]
        external_changed = (old_ids != new_ids) or any(
            _project_fingerprint(p) != _project_fingerprint(local_by_id[p["id"]])
            for p in merged
            if p["id"] in local_by_id
        )

        self.data["projects"] = merged
        if not self._lang_dirty and disk_mem.get("language") in SUPPORTED_LANG_CODES:
            self.data["language"] = disk_mem["language"]
        if self.data.get("active_project_id") not in {p["id"] for p in merged}:
            self.data["active_project_id"] = merged[0]["id"]
        return external_changed

    def save(self) -> str:
        ts = time.strftime("%H:%M:%S")
        proj = self.active_project()
        if proj:
            pid = proj["id"]
            if (
                pid in self._dirty_ids
                or pid not in self._synced_fingerprints
                or _project_fingerprint(proj) != self._synced_fingerprints.get(pid)
            ):
                proj["updated_at"] = time.strftime("%Y-%m-%d %H:%M")

        lock_path = self.path.with_name(f"{self.path.name}.lock")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.last_save_conflicts = []
        with _file_lock(lock_path):
            self.last_save_merged_external = self._merge_with_disk_locked()
            tmp = self.path.with_name(
                f"{self.path.name}.{os.getpid()}.{uuid.uuid4().hex[:6]}.tmp"
            )
            try:
                tmp.write_text(
                    json.dumps(self.data, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                os.replace(tmp, self.path)
            except Exception:
                try:
                    if tmp.exists():
                        tmp.unlink()
                except OSError:
                    pass
                raise
            self._capture_synced_state()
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
        self._dirty_ids.add(p["id"])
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
        self._dirty_ids.add(src["id"])
        self.data["active_project_id"] = src["id"]
        self.save()
        return src

    def rename_active(self, new_name: str) -> None:
        proj = self.active_project()
        proj["name"] = new_name.strip() or proj["name"]
        self._dirty_ids.add(proj["id"])
        self.save()

    def delete_active(self) -> bool:
        if len(self.projects) <= 1:
            return False
        aid = self.data["active_project_id"]
        self._deleted_ids.add(aid)
        self._dirty_ids.discard(aid)
        self.data["projects"] = [p for p in self.projects if p["id"] != aid]
        self.data["active_project_id"] = self.projects[0]["id"]
        self.save()
        # Clean up extracted bundled assets for this project if any
        proj_assets = self.assets_dir / aid
        if proj_assets.is_dir():
            shutil.rmtree(proj_assets, ignore_errors=True)
        return True

    def export_project(self, target_path: str) -> Dict[str, Any]:
        """Export active project as a self-contained portable .bpproj ZIP bundle with embedded images."""
        proj = copy.deepcopy(self.active_project())
        embedded_assets: Dict[str, Dict[str, str]] = {"fluorescence": {}, "flow": {}}
        path_to_arc: Dict[str, str] = {}
        files_to_pack: List[Tuple[str, str]] = []
        missing_paths: List[str] = []

        for mode_key in ("fluorescence", "flow"):
            st = proj.get(mode_key)
            if not isinstance(st, dict):
                continue
            imgs = st.get("images")
            if not isinstance(imgs, dict):
                continue
            for slot_key, img_path in list(imgs.items()):
                if not img_path:
                    continue
                if os.path.isfile(img_path):
                    real_p = os.path.realpath(img_path)
                    if real_p not in path_to_arc:
                        idx = len(files_to_pack) + 1
                        safe_name = _safe_asset_name(img_path, f"img_{idx}.png")
                        arc_name = f"assets/{idx:03d}_{safe_name}"
                        path_to_arc[real_p] = arc_name
                        files_to_pack.append((real_p, arc_name))
                    embedded_assets[mode_key][slot_key] = path_to_arc[real_p]
                else:
                    missing_paths.append(img_path)

        proj["format_version"] = 2
        proj["embedded_assets"] = embedded_assets

        out = Path(target_path)
        tmp = out.with_name(f"{out.name}.{os.getpid()}.{uuid.uuid4().hex[:6]}.tmp")
        try:
            with zipfile.ZipFile(tmp, "w") as zf:
                zf.writestr(
                    "project.json",
                    json.dumps(proj, ensure_ascii=False, indent=2).encode("utf-8"),
                    compress_type=zipfile.ZIP_DEFLATED,
                )
                for real_p, arc_name in files_to_pack:
                    ext = os.path.splitext(real_p)[1].lower()
                    ctype = (
                        zipfile.ZIP_STORED
                        if ext in (".png", ".jpg", ".jpeg", ".webp", ".gif")
                        else zipfile.ZIP_DEFLATED
                    )
                    zf.write(real_p, arcname=arc_name, compress_type=ctype)
            os.replace(tmp, out)
        except Exception:
            try:
                if tmp.exists():
                    tmp.unlink()
            except OSError:
                pass
            raise

        return {"embedded_count": len(files_to_pack), "missing": missing_paths}

    def import_project(self, src_path: str) -> Dict[str, Any]:
        """Validate and import a .bpproj/.bfproj bundle (ZIP with embedded images) or legacy JSON project."""
        self.last_import_missing = []
        src = Path(src_path)
        if not src.is_file():
            raise FileNotFoundError(f"Project file not found: {src_path}")

        extracted_dir: Optional[Path] = None
        new_id = uuid.uuid4().hex[:10]
        existing_ids = {p["id"] for p in self.projects}
        while new_id in existing_ids:
            new_id = uuid.uuid4().hex[:10]

        try:
            if zipfile.is_zipfile(src):
                with zipfile.ZipFile(src, "r") as zf:
                    infos = zf.infolist()
                    if len(infos) > MAX_PROJ_FILES:
                        raise ValueError(f"Archive contains too many entries ({len(infos)} > {MAX_PROJ_FILES})")
                    declared_total = sum(max(0, info.file_size) for info in infos)
                    if declared_total > MAX_PROJ_UNCOMPRESSED_BYTES:
                        raise ValueError("Archive uncompressed size exceeds safety limit (512 MB)")
                    if "project.json" not in zf.namelist():
                        raise ValueError("Archive is missing project.json")
                    pj_info = zf.getinfo("project.json")
                    if pj_info.file_size > MAX_PROJ_JSON_BYTES:
                        raise ValueError("project.json exceeds maximum allowed size")
                    with zf.open(pj_info, "r") as pj_f:
                        pj_bytes = pj_f.read(MAX_PROJ_JSON_BYTES + 1)
                    if len(pj_bytes) > MAX_PROJ_JSON_BYTES:
                        raise ValueError("project.json exceeds maximum allowed size")
                    raw = json.loads(pj_bytes.decode("utf-8"))
                    proj = validate_and_normalize_project(raw, strict=True)
                    proj["id"] = new_id

                    emb = raw.get("embedded_assets")
                    if isinstance(emb, dict):
                        target_assets = self.assets_dir / new_id
                        extracted_map: Dict[str, str] = {}
                        zf_names = set(zf.namelist())
                        total_extracted = 0
                        for mode_key in ("fluorescence", "flow"):
                            mode_emb = emb.get(mode_key)
                            if not isinstance(mode_emb, dict):
                                continue
                            for slot_key, arc_name in mode_emb.items():
                                if not isinstance(slot_key, str) or not isinstance(arc_name, str):
                                    continue
                                # Guard against zip-slip path traversal
                                norm_arc = arc_name.replace("\\", "/")
                                if (
                                    not norm_arc.startswith("assets/")
                                    or ".." in norm_arc.split("/")
                                    or norm_arc not in zf_names
                                ):
                                    continue
                                if norm_arc not in extracted_map:
                                    target_assets.mkdir(parents=True, exist_ok=True)
                                    extracted_dir = target_assets
                                    safe_file = _safe_asset_name(norm_arc, "image.png")
                                    dest = target_assets / safe_file
                                    if dest.exists():
                                        dest = target_assets / f"{uuid.uuid4().hex[:6]}_{safe_file}"
                                    with zf.open(norm_arc, "r") as src_f, open(dest, "wb") as dst_f:
                                        while True:
                                            chunk = src_f.read(65536)
                                            if not chunk:
                                                break
                                            total_extracted += len(chunk)
                                            if total_extracted > MAX_PROJ_UNCOMPRESSED_BYTES:
                                                raise ValueError("Archive uncompressed size exceeds safety limit (512 MB)")
                                            dst_f.write(chunk)
                                    extracted_map[norm_arc] = str(dest)
                                proj[mode_key]["images"][slot_key] = extracted_map[norm_arc]
            else:
                raw = json.loads(src.read_text(encoding="utf-8"))
                proj = validate_and_normalize_project(raw, strict=True)
                proj["id"] = new_id

                # Optional inline base64 images support
                emb_b64 = raw.get("embedded_images")
                if isinstance(emb_b64, dict):
                    target_assets = self.assets_dir / new_id
                    for mode_key in ("fluorescence", "flow"):
                        mode_b64 = emb_b64.get(mode_key)
                        if not isinstance(mode_b64, dict):
                            continue
                        for slot_key, entry in mode_b64.items():
                            if not isinstance(entry, dict) or not isinstance(entry.get("data"), str):
                                continue
                            try:
                                blob = base64.b64decode(entry["data"])
                            except Exception:
                                continue
                            target_assets.mkdir(parents=True, exist_ok=True)
                            extracted_dir = target_assets
                            fname = _safe_asset_name(str(entry.get("filename", f"{slot_key}.png")))
                            dest = target_assets / f"{mode_key}_{slot_key.replace(',', '_')}_{fname}"
                            dest.write_bytes(blob)
                            proj[mode_key]["images"][slot_key] = str(dest)
        except Exception:
            if extracted_dir is not None and extracted_dir.is_dir():
                shutil.rmtree(extracted_dir, ignore_errors=True)
            raise

        # Record any missing image files so the caller can warn the user
        missing: List[Dict[str, str]] = []
        for mode_key in ("fluorescence", "flow"):
            st = proj[mode_key]
            rows, cols = int(st["rows"]), int(st["cols"])
            for slot_key, img_path in st.get("images", {}).items():
                if not img_path:
                    continue
                parts = slot_key.split(",")
                if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                    r, c = int(parts[0]), int(parts[1])
                    if not (0 <= r < rows and 0 <= c < cols):
                        continue
                if not os.path.isfile(img_path):
                    missing.append({"mode": mode_key, "key": slot_key, "path": img_path})
        self.last_import_missing = missing

        # Commit atomically with rollback on save error
        prev_active = self.data.get("active_project_id")
        self.projects.append(proj)
        self._dirty_ids.add(proj["id"])
        self.data["active_project_id"] = proj["id"]
        try:
            self.save()
        except Exception:
            self.projects[:] = [p for p in self.projects if p["id"] != proj["id"]]
            self._dirty_ids.discard(proj["id"])
            self.data["active_project_id"] = prev_active
            if extracted_dir is not None and extracted_dir.is_dir():
                shutil.rmtree(extracted_dir, ignore_errors=True)
            raise
        return proj
