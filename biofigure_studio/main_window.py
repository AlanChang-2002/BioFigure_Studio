"""BioFigure Studio — Clean minimalist 4-step PyQt6 figure studio with persistent project memory."""
from __future__ import annotations

import base64
import copy
import os
import re
import time
from html import escape
from pathlib import Path
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QBuffer, QIODevice, QMimeData, QRectF, QSize, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QDesktopServices, QIcon, QImage, QIntValidator, QKeySequence, QPainter, QPixmap
from PyQt6.QtSvg import QSvgGenerator
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from . import __version__
from .canvas_widget import FigureCanvasWidget, natural_sort_paths
from .i18n import LANGUAGES, language_display_name, tr
from .models import (
    ProjectStore,
    has_custom_preset_content,
    make_flow_state,
    make_fluoro_state,
    normalize_flow_state,
    normalize_fluoro_state,
)
from .pptx_exporter import export_editable_pptx
from .renderer import (
    ImageCache,
    compute_layout,
    inspect_invalid_images,
    load_qimage,
    render_figure,
    render_to_qimage,
)

GITHUB_PROFILE_URL = "https://github.com/AlanChang-2002"
GITHUB_REPO_URL = "https://github.com/AlanChang-2002/BioFigure_Studio"
LICENSE_URL = "https://www.gnu.org/licenses/gpl-3.0.html"

APP_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #FFFFFF;
    color: #0F172A;
    font-family: "PingFang TC", "PingFang SC", "Hiragino Sans", "Apple SD Gothic Neo",
                 "Microsoft JhengHei", "Microsoft YaHei", "Yu Gothic UI", "Malgun Gothic",
                 "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
}
QFrame#TopBar {
    background-color: #FFFFFF;
    border-bottom: 1px solid #E2E8F0;
}
QFrame#SidebarPanel {
    background-color: #F8FAFC;
    border-right: 1px solid #E2E8F0;
}
QFrame#InspectorPanel {
    background-color: #FFFFFF;
    border-left: 1px solid #E2E8F0;
}
QFrame#StepGuideBar {
    background-color: #F8FAFC;
    border-bottom: 1px solid #E2E8F0;
}
QLabel#StepPill {
    font-size: 12px;
    font-weight: 600;
    color: #1E293B;
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 3px 10px;
}
QLabel#StepArrow {
    font-size: 12px;
    color: #94A3B8;
    background: transparent;
}
QFrame#CanvasToolbar {
    background-color: #FFFFFF;
    border-bottom: 1px solid #E2E8F0;
}
QFrame#StepCard {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
}
QLabel#BrandTitle {
    font-size: 15px;
    font-weight: 700;
    color: #0F172A;
}
QLabel#BrandSub {
    font-size: 11px;
    color: #64748B;
}
QPushButton#VersionBtn {
    background-color: #F8FAFC;
    color: #334155;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 5px 11px;
    font-size: 11px;
    font-weight: 600;
}
QPushButton#VersionBtn:hover {
    background-color: #EFF6FF;
    border-color: #93C5FD;
    color: #1D4ED8;
}
QPushButton#VersionBtn:pressed {
    background-color: #DBEAFE;
}
QFrame#AboutInfoCard {
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
}
QLabel#SavePill {
    font-size: 11px;
    color: #15803D;
    background-color: #F0FDF4;
    border: 1px solid #BBF7D0;
    border-radius: 10px;
    padding: 3px 9px;
}
QLabel#StepHeader {
    font-size: 12px;
    font-weight: 700;
    color: #1E293B;
}
QPushButton {
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 5px 10px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #F8FAFC;
    border-color: #94A3B8;
}
QPushButton:pressed {
    background-color: #E2E8F0;
}
QPushButton#PrimaryBtn {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #1D4ED8;
    font-weight: 600;
    padding: 6px 13px;
}
QPushButton#PrimaryBtn:hover {
    background-color: #1D4ED8;
}
QPushButton#ModeBtn {
    background-color: transparent;
    color: #475569;
    border: none;
    border-radius: 6px;
    padding: 6px 16px;
    font-weight: 600;
}
QPushButton#ModeBtn:hover {
    color: #0F172A;
    background-color: #E2E8F0;
}
QPushButton#ModeBtn[active="true"] {
    background-color: #FFFFFF;
    color: #1D4ED8;
    border: 1px solid #CBD5E1;
}
QPushButton#PresetBtn {
    text-align: left;
    padding: 6px 9px;
    font-size: 12px;
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
}
QPushButton#PresetBtn:hover {
    background-color: #EFF6FF;
    border-color: #93C5FD;
    color: #1D4ED8;
}
QPushButton#SidebarBtn {
    padding: 4px 5px;
    font-size: 11px;
}
QPushButton#StepperBtn {
    background-color: #F8FAFC;
    color: #1E293B;
    border: 1px solid #CBD5E1;
    border-radius: 5px;
    padding: 0px;
    font-size: 14px;
    font-weight: 700;
}
QPushButton#StepperBtn:hover {
    background-color: #EFF6FF;
    border-color: #93C5FD;
    color: #1D4ED8;
}
QPushButton#StepperBtn:pressed {
    background-color: #DBEAFE;
}
QPushButton#StepperBtn:disabled {
    color: #CBD5E1;
    background-color: #F8FAFC;
    border-color: #E2E8F0;
}
QLineEdit#StepperEdit {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 5px;
    padding: 2px 4px;
    font-weight: 600;
    color: #0F172A;
}
QLineEdit#StepperEdit:focus {
    border-color: #2563EB;
}
QFrame#ModeSwitchBox {
    background-color: #F1F5F9;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 2px;
}
QListWidget#ProjectList {
    background-color: transparent;
    border: none;
    outline: none;
}
QListWidget#ProjectList::item {
    padding: 8px 9px;
    margin: 2px 0;
    border-radius: 6px;
    color: #1E293B;
}
QListWidget#ProjectList::item:hover {
    background-color: #E2E8F0;
}
QListWidget#ProjectList::item:selected {
    background-color: #EFF6FF;
    color: #1D4ED8;
    border: 1px solid #BFDBFE;
    font-weight: 600;
}
QLineEdit, QComboBox {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 5px;
    padding: 4px 7px;
    min-height: 22px;
}
QLineEdit:focus, QComboBox:focus {
    border-color: #2563EB;
}
QComboBox#LangCombo {
    background-color: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 3px 9px;
    font-size: 12px;
    font-weight: 600;
    color: #1E293B;
    min-height: 24px;
}
QComboBox#LangCombo:hover {
    background-color: #EFF6FF;
    border-color: #93C5FD;
    color: #1D4ED8;
}
QComboBox#LangCombo:focus {
    border-color: #2563EB;
}
QScrollArea {
    border: none;
    background-color: transparent;
}
"""


def _safe_filename(name: str, fallback: str = "BioFigure") -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", (name or "").strip())
    cleaned = cleaned.strip(" .")
    return cleaned or fallback


class _NoWheelLineEdit(QLineEdit):
    """QLineEdit that ignores mouse wheel events so scrolling never alters numbers."""

    def wheelEvent(self, event) -> None:
        event.ignore()


class NumericStepper(QWidget):
    """Cross-platform HiDPI-safe [ - ] [ value ] [ + ] numeric stepper with auto-repeat."""

    valueChanged = pyqtSignal(int)

    def __init__(
        self,
        minimum: int,
        maximum: int,
        value: int,
        step: int = 1,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._min = int(minimum)
        self._max = int(maximum)
        self._step = max(1, int(step))
        self._value = max(self._min, min(self._max, int(value)))

        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(3)

        self.btn_minus = QPushButton("−")
        self.btn_minus.setObjectName("StepperBtn")
        self.btn_minus.setFixedSize(24, 24)
        self.btn_minus.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_minus.setAutoRepeat(True)
        self.btn_minus.setAutoRepeatDelay(350)
        self.btn_minus.setAutoRepeatInterval(75)
        self.btn_minus.clicked.connect(self._decrement)

        self.edit = _NoWheelLineEdit(str(self._value))
        self.edit.setObjectName("StepperEdit")
        self.edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.edit.setFixedSize(40, 24)
        self.edit.setValidator(QIntValidator(self._min, self._max, self))
        self.edit.editingFinished.connect(self._commit_text)
        self.edit.returnPressed.connect(self._commit_text)

        self.btn_plus = QPushButton("+")
        self.btn_plus.setObjectName("StepperBtn")
        self.btn_plus.setFixedSize(24, 24)
        self.btn_plus.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_plus.setAutoRepeat(True)
        self.btn_plus.setAutoRepeatDelay(350)
        self.btn_plus.setAutoRepeatInterval(75)
        self.btn_plus.clicked.connect(self._increment)

        h.addWidget(self.btn_minus)
        h.addWidget(self.edit)
        h.addWidget(self.btn_plus)
        self._sync_buttons()

    def wheelEvent(self, event) -> None:
        event.ignore()

    def value(self) -> int:
        return self._value

    def setValue(self, val: int, emit: bool = True) -> None:
        clamped = max(self._min, min(self._max, int(val)))
        changed = clamped != self._value
        self._value = clamped
        self.edit.setText(str(self._value))
        self._sync_buttons()
        if changed and emit:
            self.valueChanged.emit(self._value)

    def _sync_buttons(self) -> None:
        self.btn_minus.setEnabled(self._value > self._min)
        self.btn_plus.setEnabled(self._value < self._max)

    def _decrement(self) -> None:
        self.setValue(self._value - self._step, emit=True)

    def _increment(self) -> None:
        self.setValue(self._value + self._step, emit=True)

    def _commit_text(self) -> None:
        txt = self.edit.text().strip()
        try:
            parsed = int(txt)
        except ValueError:
            self.edit.setText(str(self._value))
            return
        self.setValue(parsed, emit=True)


class AboutDialog(QDialog):
    """Classic desktop About dialog showing App icon, Version, Author, GitHub, and License."""

    def __init__(self, lang: str, icon_path: Optional[Path] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle(tr("about_title", lang))
        self.setMinimumWidth(430)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 18)
        root.setSpacing(12)

        # Classic centered app header: large icon + title + subtitle
        if icon_path and icon_path.exists():
            ic = QLabel()
            pm = QPixmap(str(icon_path)).scaled(
                68, 68, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            ic.setPixmap(pm)
            ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
            root.addWidget(ic)

        lbl_name = QLabel("BioFigure Studio")
        lbl_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_name.setStyleSheet("font-size: 19px; font-weight: 700; color: #0F172A;")
        root.addWidget(lbl_name)

        lbl_desc = QLabel(tr("about_desc", lang))
        lbl_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_desc.setWordWrap(True)
        lbl_desc.setStyleSheet("font-size: 12px; color: #64748B;")
        root.addWidget(lbl_desc)

        # Info card: Version, Author, GitHub Homepage, License
        card = QFrame()
        card.setObjectName("AboutInfoCard")
        form = QFormLayout(card)
        form.setContentsMargins(16, 12, 16, 12)
        form.setSpacing(8)

        def make_key_label(text: str) -> QLabel:
            lbl = QLabel(text)
            lbl.setStyleSheet("background: transparent; font-size: 12px; font-weight: 600; color: #334155;")
            return lbl

        def make_value_label(text: str) -> QLabel:
            lbl = QLabel(text)
            lbl.setStyleSheet("background: transparent; font-size: 12px; font-weight: 600; color: #0F172A;")
            return lbl

        def make_link_label(html_text: str) -> QLabel:
            lbl = QLabel(html_text)
            lbl.setOpenExternalLinks(True)
            lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
            lbl.setStyleSheet("background: transparent; font-size: 12px;")
            return lbl

        form.addRow(
            make_key_label(tr("about_version_label", lang)),
            make_value_label(__version__),
        )
        form.addRow(
            make_key_label(tr("about_author_label", lang)),
            make_link_label(
                f'<a href="{GITHUB_PROFILE_URL}" style="color:#2563EB; font-weight:600; text-decoration:none;">'
                "AlanChang-2002</a>"
            ),
        )
        form.addRow(
            make_key_label(tr("about_github_label", lang)),
            make_link_label(
                f'<a href="{GITHUB_REPO_URL}" style="color:#2563EB; text-decoration:none;">'
                f"{GITHUB_REPO_URL}</a>"
            ),
        )
        form.addRow(
            make_key_label(tr("about_license_label", lang)),
            make_link_label(
                f'<a href="{LICENSE_URL}" style="color:#15803D; font-weight:600; text-decoration:none;">'
                f'{escape(tr("about_license_name", lang))}</a>'
            ),
        )
        root.addWidget(card)

        # License explanation note
        lbl_note = QLabel(tr("about_license_note", lang))
        lbl_note.setWordWrap(True)
        lbl_note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_note.setStyleSheet("font-size: 11px; color: #64748B;")
        root.addWidget(lbl_note)

        # Action buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_row.addStretch(1)
        btn_gh = QPushButton(tr("about_btn_github", lang))
        btn_gh.setObjectName("PrimaryBtn")
        btn_gh.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_gh.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(GITHUB_REPO_URL)))
        btn_close = QPushButton(tr("about_btn_close", lang))
        btn_close.clicked.connect(self.accept)
        btn_row.addWidget(btn_gh)
        btn_row.addWidget(btn_close)
        btn_row.addStretch(1)
        root.addLayout(btn_row)


class MainWindow(QMainWindow):
    def __init__(self, icon_path: Optional[Path] = None, memory_path: Optional[Path] = None):
        super().__init__()
        self.resize(1380, 860)
        if icon_path and icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))
        self._icon_path = icon_path

        self.store = ProjectStore(path=memory_path)
        self._lang: str = self.store.get_language()
        self._last_saved_ts: str = ""
        self.cache = ImageCache()
        self._building_inspector = False
        self._sp_rows: Optional[NumericStepper] = None
        self._sp_cols: Optional[NumericStepper] = None
        self._col_labels_layout: Optional[QGridLayout] = None
        self._row_settings_layout: Optional[QVBoxLayout] = None
        self._undo_stacks: Dict[str, List[Dict[str, Any]]] = {}
        self._redo_stacks: Dict[str, List[Dict[str, Any]]] = {}
        self._last_undo_coalesce_key: Optional[str] = None
        self._last_undo_coalesce_ts: float = 0.0
        self._max_undo_depth: int = 50

        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(350)
        self._save_timer.timeout.connect(self._flush_save)

        self._build_ui()
        self._apply_translations(rebuild_inspector=False)
        self._refresh_project_list()
        self._load_active_project_into_ui()

        if self.store.recovery_backup_path is not None:
            self._show_status(
                self._t("dlg_memory_corrupt_title")
                + f": {self.store.recovery_backup_path.name}"
            )
            if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
                QTimer.singleShot(200, self._notify_memory_recovery)

    def _t(self, key: str, **kwargs) -> str:
        return tr(key, self._lang, **kwargs)

    def show_fitted(self) -> None:
        """Resize cleanly to fit the active screen's available work area and center."""
        screen = self.screen() or QApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            w = min(1380, max(960, int(avail.width() * 0.94)))
            h = min(860, max(640, int(avail.height() * 0.92)))
            w = min(w, avail.width())
            h = min(h, avail.height())
            self.resize(w, h)
            x = avail.x() + max(0, (avail.width() - w) // 2)
            y = avail.y() + max(0, (avail.height() - h) // 2)
            self.move(x, y)
        self.show()

    def _active_mode(self) -> str:
        return self.store.active_project().get("mode", "fluorescence")

    def _active_state(self) -> Dict[str, Any]:
        proj = self.store.active_project()
        mode = self._active_mode()
        return proj["flow"] if mode == "flow" else proj["fluorescence"]

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        central = QWidget()
        root_v = QVBoxLayout(central)
        root_v.setContentsMargins(0, 0, 0, 0)
        root_v.setSpacing(0)

        # === 1. Leica LAS X Top Instrument Bar ===
        top_bar = QFrame()
        top_bar.setObjectName("TopBar")
        top_bar.setMinimumHeight(58)
        top_h = QHBoxLayout(top_bar)
        top_h.setContentsMargins(14, 6, 14, 6)
        top_h.setSpacing(12)

        # Toggle sidebar button
        self.btn_toggle_sidebar = QPushButton("☰")
        self.btn_toggle_sidebar.setFixedSize(32, 32)
        self.btn_toggle_sidebar.clicked.connect(self._toggle_sidebar)
        top_h.addWidget(self.btn_toggle_sidebar)

        # Icon + Brand
        if self._icon_path and self._icon_path.exists():
            ic_lbl = QLabel()
            pm = QPixmap(str(self._icon_path)).scaled(
                30, 30, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            ic_lbl.setPixmap(pm)
            top_h.addWidget(ic_lbl)

        brand_box = QVBoxLayout()
        brand_box.setSpacing(0)
        brand_title = QLabel("BioFigure Studio")
        brand_title.setObjectName("BrandTitle")
        self.lbl_brand_sub = QLabel()
        self.lbl_brand_sub.setObjectName("BrandSub")
        brand_box.addWidget(brand_title)
        brand_box.addWidget(self.lbl_brand_sub)
        top_h.addLayout(brand_box)

        # Top-left Language Switcher
        self.cmb_lang = QComboBox()
        self.cmb_lang.setObjectName("LangCombo")
        self.cmb_lang.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.cmb_lang.setCursor(Qt.CursorShape.PointingHandCursor)
        for code, native_name in LANGUAGES:
            self.cmb_lang.addItem(f"🌐 {native_name}", code)
        lang_idx = max(0, self.cmb_lang.findData(self._lang))
        self.cmb_lang.setCurrentIndex(lang_idx)
        self.cmb_lang.currentIndexChanged.connect(self._on_language_changed)
        top_h.addWidget(self.cmb_lang)

        top_h.addStretch(1)

        # Leica Mode Switcher
        mode_box = QFrame()
        mode_box.setObjectName("ModeSwitchBox")
        mode_h = QHBoxLayout(mode_box)
        mode_h.setContentsMargins(3, 3, 3, 3)
        mode_h.setSpacing(4)
        self.btn_mode_fluoro = QPushButton()
        self.btn_mode_fluoro.setObjectName("ModeBtn")
        self.btn_mode_fluoro.clicked.connect(lambda: self._switch_mode("fluorescence"))
        self.btn_mode_flow = QPushButton()
        self.btn_mode_flow.setObjectName("ModeBtn")
        self.btn_mode_flow.clicked.connect(lambda: self._switch_mode("flow"))
        mode_h.addWidget(self.btn_mode_fluoro)
        mode_h.addWidget(self.btn_mode_flow)
        top_h.addWidget(mode_box)

        top_h.addStretch(1)

        # Auto-save pill + Quick Office Actions + Version Pill
        self.lbl_save = QLabel()
        self.lbl_save.setObjectName("SavePill")
        top_h.addWidget(self.lbl_save)

        self.btn_copy_office = QPushButton()
        self.btn_copy_office.clicked.connect(self._copy_office_clipboard)
        top_h.addWidget(self.btn_copy_office)

        self.btn_export_pptx = QPushButton()
        self.btn_export_pptx.setObjectName("PrimaryBtn")
        self.btn_export_pptx.clicked.connect(self._export_pptx)
        top_h.addWidget(self.btn_export_pptx)

        self.btn_version = QPushButton(__version__)
        self.btn_version.setObjectName("VersionBtn")
        self.btn_version.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_version.clicked.connect(self._show_about_dialog)
        top_h.addWidget(self.btn_version)

        root_v.addWidget(top_bar)

        # === Clean 4-Step Workflow Strip ===
        step_bar = QFrame()
        step_bar.setObjectName("StepGuideBar")
        step_bar.setMinimumHeight(36)
        step_h = QHBoxLayout(step_bar)
        step_h.setContentsMargins(16, 4, 16, 4)
        step_h.setSpacing(8)
        step_h.addStretch(1)
        self.step_pills = []
        for idx in range(4):
            lbl = QLabel()
            lbl.setObjectName("StepPill")
            self.step_pills.append(lbl)
            step_h.addWidget(lbl)
            if idx < 3:
                arr = QLabel("→")
                arr.setObjectName("StepArrow")
                step_h.addWidget(arr)
        step_h.addStretch(1)
        root_v.addWidget(step_bar)

        # === 2. Main 3-Pane Workspace (Project Tree | Live Canvas | 4-Step Inspector) ===
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(1)

        # --- Left: Project Navigator ---
        self.sidebar = QFrame()
        self.sidebar.setObjectName("SidebarPanel")
        self.sidebar.setMinimumWidth(215)
        self.sidebar.setMaximumWidth(290)
        sb_v = QVBoxLayout(self.sidebar)
        sb_v.setContentsMargins(10, 12, 10, 10)
        sb_v.setSpacing(8)

        sb_hdr = QHBoxLayout()
        self.lbl_sidebar_title = QLabel()
        self.lbl_sidebar_title.setStyleSheet("font-size: 13px; font-weight: 700; color: #0F172A; background: transparent;")
        self.btn_new_proj = QPushButton()
        self.btn_new_proj.setFixedHeight(26)
        self.btn_new_proj.clicked.connect(self._add_project)
        sb_hdr.addWidget(self.lbl_sidebar_title)
        sb_hdr.addStretch()
        sb_hdr.addWidget(self.btn_new_proj)
        sb_v.addLayout(sb_hdr)

        self.lbl_sidebar_hint = QLabel()
        self.lbl_sidebar_hint.setWordWrap(True)
        self.lbl_sidebar_hint.setStyleSheet("font-size: 11px; color: #64748B; background: transparent;")
        sb_v.addWidget(self.lbl_sidebar_hint)

        self.project_list = QListWidget()
        self.project_list.setObjectName("ProjectList")
        self.project_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.project_list.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.project_list.currentRowChanged.connect(self._on_project_selected)
        sb_v.addWidget(self.project_list, 1)

        # Project management buttons
        p_grid = QGridLayout()
        p_grid.setSpacing(5)
        self.btn_dup = QPushButton()
        self.btn_dup.setObjectName("SidebarBtn")
        self.btn_dup.clicked.connect(self._duplicate_project)
        self.btn_ren = QPushButton()
        self.btn_ren.setObjectName("SidebarBtn")
        self.btn_ren.clicked.connect(self._rename_project)
        self.btn_del = QPushButton()
        self.btn_del.setObjectName("SidebarBtn")
        self.btn_del.clicked.connect(self._delete_project)
        self.btn_exp_p = QPushButton()
        self.btn_exp_p.setObjectName("SidebarBtn")
        self.btn_exp_p.clicked.connect(self._export_project_file)
        self.btn_imp_p = QPushButton()
        self.btn_imp_p.setObjectName("SidebarBtn")
        self.btn_imp_p.clicked.connect(self._import_project_file)
        p_grid.addWidget(self.btn_dup, 0, 0, 1, 2)
        p_grid.addWidget(self.btn_ren, 0, 2, 1, 2)
        p_grid.addWidget(self.btn_del, 0, 4, 1, 2)
        p_grid.addWidget(self.btn_exp_p, 1, 0, 1, 3)
        p_grid.addWidget(self.btn_imp_p, 1, 3, 1, 3)
        sb_v.addLayout(p_grid)

        splitter.addWidget(self.sidebar)

        # --- Center: Canvas Toolbar + Scrollable Drag-Drop Canvas ---
        center_w = QWidget()
        center_v = QVBoxLayout(center_w)
        center_v.setContentsMargins(0, 0, 0, 0)
        center_v.setSpacing(0)

        c_bar = QFrame()
        c_bar.setObjectName("CanvasToolbar")
        c_bar.setMinimumHeight(42)
        c_h = QHBoxLayout(c_bar)
        c_h.setContentsMargins(12, 4, 12, 4)
        c_h.setSpacing(8)

        self.lbl_canvas_hint = QLabel()
        self.lbl_canvas_hint.setStyleSheet("font-size: 12px; color: #475569;")
        c_h.addWidget(self.lbl_canvas_hint)
        c_h.addStretch()

        self.btn_undo = QPushButton("↶")
        self.btn_undo.setFixedWidth(30)
        self.btn_undo.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_undo.clicked.connect(self._undo)
        self.btn_redo = QPushButton("↷")
        self.btn_redo.setFixedWidth(30)
        self.btn_redo.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_redo.clicked.connect(self._redo)
        c_h.addWidget(self.btn_undo)
        c_h.addWidget(self.btn_redo)

        self.btn_batch = QPushButton()
        self.btn_batch.clicked.connect(self._batch_pick_images)
        self.btn_clear_imgs = QPushButton()
        self.btn_clear_imgs.clicked.connect(lambda _=False: self._clear_images(confirm=True))
        c_h.addWidget(self.btn_batch)
        c_h.addWidget(self.btn_clear_imgs)

        self.cmb_zoom = QComboBox()
        self.cmb_zoom.addItems(["60%", "75%", "90%", "100%", "125%", "150%"])
        self.cmb_zoom.setCurrentText("90%")
        self.cmb_zoom.setFixedWidth(78)
        self.cmb_zoom.currentTextChanged.connect(self._on_zoom_changed)
        c_h.addWidget(self.cmb_zoom)

        center_v.addWidget(c_bar)

        self.canvas_scroll = QScrollArea()
        self.canvas_scroll.setWidgetResizable(False)
        self.canvas_scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.canvas_scroll.setStyleSheet("background-color: #F1F5F9; border: none;")
        self.canvas = FigureCanvasWidget(self.cache, lang=self._lang)
        self.canvas.set_zoom(0.9)
        self.canvas.aboutToMutate.connect(self._push_undo)
        self.canvas.stateChanged.connect(self._on_canvas_state_changed)
        self.canvas.statusMessage.connect(self._show_status)
        self.canvas_scroll.setWidget(self.canvas)
        center_v.addWidget(self.canvas_scroll, 1)

        splitter.addWidget(center_w)

        # --- Right: 4-Step Minimalist White Inspector ---
        inspector_frame = QFrame()
        inspector_frame.setObjectName("InspectorPanel")
        inspector_frame.setMinimumWidth(385)
        inspector_frame.setMaximumWidth(440)
        ins_outer = QVBoxLayout(inspector_frame)
        ins_outer.setContentsMargins(0, 0, 0, 0)

        self.inspector_scroll = QScrollArea()
        self.inspector_scroll.setWidgetResizable(True)
        self.inspector_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.inspector_body = QWidget()
        self.inspector_layout = QVBoxLayout(self.inspector_body)
        self.inspector_layout.setContentsMargins(12, 12, 12, 16)
        self.inspector_layout.setSpacing(10)
        self.inspector_scroll.setWidget(self.inspector_body)
        ins_outer.addWidget(self.inspector_scroll)

        splitter.addWidget(inspector_frame)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        splitter.setSizes([225, 765, 390])

        root_v.addWidget(splitter, 1)
        self.setCentralWidget(central)
        self.statusBar().showMessage(self._t("status_ready"))

        # Native menu bar "About BioFigure Studio" entry (appears in macOS App menu)
        app_menu = self.menuBar().addMenu("BioFigure Studio")
        self.act_about = QAction(self._t("about_title"), self)
        self.act_about.setMenuRole(QAction.MenuRole.AboutRole)
        self.act_about.triggered.connect(self._show_about_dialog)
        app_menu.addAction(self.act_about)

        # Edit menu with Undo / Redo shortcuts (deduplicated across macOS/Windows/Linux)
        self.edit_menu = self.menuBar().addMenu(self._t("menu_edit"))
        self.act_undo = QAction(self._t("act_undo"), self)
        self.act_undo.setShortcut(QKeySequence.StandardKey.Undo)
        self.act_undo.triggered.connect(self._undo)
        self.act_redo = QAction(self._t("act_redo"), self)
        redo_seqs: List[QKeySequence] = []
        seen_redo: set[str] = set()
        for seq in (
            *QKeySequence.keyBindings(QKeySequence.StandardKey.Redo),
            QKeySequence("Ctrl+Shift+Z"),
            QKeySequence("Ctrl+Y"),
        ):
            portable = seq.toString(QKeySequence.SequenceFormat.PortableText)
            if portable and portable not in seen_redo:
                seen_redo.add(portable)
                redo_seqs.append(seq)
        self.act_redo.setShortcuts(redo_seqs)
        self.act_redo.triggered.connect(self._redo)
        self.edit_menu.addAction(self.act_undo)
        self.edit_menu.addAction(self.act_redo)
        self._sync_undo_actions()

    def _apply_translations(self, rebuild_inspector: bool = True) -> None:
        """Apply active language to all persistent UI widgets live."""
        self.setWindowTitle(self._t("window_title", version=__version__))
        self.btn_toggle_sidebar.setToolTip(self._t("sidebar_toggle_tip"))
        self.lbl_brand_sub.setText(self._t("brand_sub"))
        self.cmb_lang.setToolTip(self._t("lang_tooltip"))

        self.btn_mode_fluoro.setText(self._t("mode_fluoro"))
        self.btn_mode_flow.setText(self._t("mode_flow"))
        if self._last_saved_ts:
            self.lbl_save.setText(self._t("save_saved_at", ts=self._last_saved_ts))
        else:
            self.lbl_save.setText(self._t("save_saved"))
        self.btn_copy_office.setText(self._t("btn_copy_office"))
        self.btn_export_pptx.setText(self._t("btn_export_pptx"))
        self.btn_version.setToolTip(self._t("version_tooltip"))
        self.act_about.setText(self._t("about_title"))

        for idx, lbl in enumerate(self.step_pills):
            lbl.setText(self._t(f"step_pill_{idx + 1}"))

        self.lbl_sidebar_title.setText(self._t("sidebar_title"))
        self.btn_new_proj.setText(self._t("btn_new_project"))
        self.lbl_sidebar_hint.setText(self._t("sidebar_hint"))
        self.btn_dup.setText(self._t("btn_duplicate"))
        self.btn_ren.setText(self._t("btn_rename"))
        self.btn_del.setText(self._t("btn_delete"))
        self.btn_exp_p.setText(self._t("btn_export_backup"))
        self.btn_imp_p.setText(self._t("btn_import_project"))

        self.lbl_canvas_hint.setText(self._t("canvas_hint"))
        self.btn_undo.setToolTip(self._t("btn_undo_tip"))
        self.btn_redo.setToolTip(self._t("btn_redo_tip"))
        self.edit_menu.setTitle(self._t("menu_edit"))
        self.act_undo.setText(self._t("act_undo"))
        self.act_redo.setText(self._t("act_redo"))
        self.btn_batch.setText(self._t("btn_batch_pick"))
        self.btn_clear_imgs.setText(self._t("btn_clear_images"))

        self.canvas.set_language(self._lang)
        self._refresh_project_list()
        if rebuild_inspector:
            self._rebuild_inspector()

    def _on_language_changed(self, index: int) -> None:
        code = self.cmb_lang.itemData(index)
        if not code or code == self._lang:
            return
        self._lang = code
        self.store.set_language(code)
        self._apply_translations(rebuild_inspector=True)
        self._show_status(self._t("status_lang_changed", lang_name=language_display_name(code)))

    def _show_about_dialog(self) -> None:
        dlg = AboutDialog(self._lang, icon_path=self._icon_path, parent=self)
        dlg.exec()

    # ------------------------------------------------------------------
    # Inspector Dynamic Builder (Clean 4-Step Workflow)
    # ------------------------------------------------------------------
    def _clear_layout(self, layout) -> None:
        if layout is None:
            return
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
            elif item.layout() is not None:
                self._clear_layout(item.layout())

    def _make_step_card(self, title: str) -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setObjectName("StepCard")
        v = QVBoxLayout(card)
        v.setContentsMargins(10, 9, 10, 10)
        v.setSpacing(7)
        lbl = QLabel(title)
        lbl.setObjectName("StepHeader")
        v.addWidget(lbl)
        return card, v

    def _rebuild_col_labels_section(self) -> None:
        if self._col_labels_layout is None:
            return
        self._clear_layout(self._col_labels_layout)
        st = self._active_state()
        for idx, txt in enumerate(st["col_labels"]):
            ed = QLineEdit(txt)
            ed.setPlaceholderText(f"Group {chr(65 + idx)}" if idx < 26 else f"Group {idx + 1}")
            ed.textChanged.connect(lambda val, i=idx: self._update_col_label(i, val))
            self._col_labels_layout.addWidget(ed, idx // 2, idx % 2)

    def _rebuild_row_settings_section(self) -> None:
        if self._row_settings_layout is None:
            return
        self._clear_layout(self._row_settings_layout)
        mode = self._active_mode()
        st = self._active_state()

        if mode == "fluorescence":
            self._row_settings_layout.addWidget(QLabel(self._t("lbl_fluoro_channels")))
            for r in range(int(st["rows"])):
                rh = QHBoxLayout()
                rh.setSpacing(6)
                ed = QLineEdit(st["row_labels"][r])
                ed.textChanged.connect(lambda val, idx=r: self._update_row_label(idx, val))
                btn_c = QPushButton()
                btn_c.setFixedSize(26, 26)
                btn_c.setStyleSheet(
                    f"background-color: {st['row_colors'][r]}; border: 1px solid #94A3B8; border-radius: 5px;"
                )
                btn_c.clicked.connect(lambda _=False, idx=r: self._pick_row_color(idx))
                rh.addWidget(ed, 1)
                rh.addWidget(btn_c)
                self._row_settings_layout.addLayout(rh)
        else:
            for r in range(int(st["rows"])):
                rcfg = st["row_configs"][r]
                row_lbl = QLabel(self._t("lbl_flow_row_cfg", n=r + 1))
                row_lbl.setStyleSheet("font-weight: 600; color: #334155; margin-top: 4px;")
                self._row_settings_layout.addWidget(row_lbl)

                rg = QGridLayout()
                rg.setSpacing(4)
                ed_y = QLineEdit(rcfg.get("y_label", ""))
                ed_y.setPlaceholderText(self._t("ph_y_axis"))
                ed_y.textChanged.connect(lambda val, idx=r: self._update_flow_row(idx, "y_label", val))

                ed_x = QLineEdit(rcfg.get("x_label", ""))
                ed_x.setPlaceholderText(self._t("ph_x_axis"))
                ed_x.textChanged.connect(lambda val, idx=r: self._update_flow_row(idx, "x_label", val))

                rg.addWidget(QLabel(self._t("lbl_y_axis")), 0, 0)
                rg.addWidget(ed_y, 0, 1)
                rg.addWidget(QLabel(self._t("lbl_x_axis")), 0, 2)
                rg.addWidget(ed_x, 0, 3)

                if st.get("show_gating_header", False):
                    ed_p = QLineEdit(rcfg.get("panel_letter", ""))
                    ed_p.setFixedWidth(36)
                    ed_p.setPlaceholderText("A")
                    ed_p.textChanged.connect(lambda val, idx=r: self._update_flow_row(idx, "panel_letter", val))

                    ed_g = QLineEdit(rcfg.get("gating_text", ""))
                    ed_g.setPlaceholderText("Gated on Singlets / Live / Gate 1")
                    ed_g.textChanged.connect(lambda val, idx=r: self._update_flow_row(idx, "gating_text", val))
                    rg.addWidget(QLabel(self._t("lbl_panel_short")), 1, 0)
                    rg.addWidget(ed_p, 1, 1)
                    rg.addWidget(QLabel(self._t("lbl_gate_short")), 1, 2)
                    rg.addWidget(ed_g, 1, 3)

                if st.get("show_right_label", False):
                    ed_r = QLineEdit(rcfg.get("right_label", ""))
                    ed_r.setPlaceholderText("% of Parent")
                    ed_r.textChanged.connect(lambda val, idx=r: self._update_flow_row(idx, "right_label", val))
                    rg.addWidget(QLabel(self._t("lbl_right_short")), 2, 0)
                    rg.addWidget(ed_r, 2, 1, 1, 3)

                self._row_settings_layout.addLayout(rg)

    def _rebuild_inspector(self) -> None:
        self._building_inspector = True
        new_body = QWidget()
        self.inspector_layout = QVBoxLayout(new_body)
        self.inspector_layout.setContentsMargins(12, 12, 12, 16)
        self.inspector_layout.setSpacing(10)
        self.inspector_body = new_body
        mode = self._active_mode()
        st = self._active_state()

        # === STEP 1: Presets & Grid ===
        c1, v1 = self._make_step_card(self._t("step1_title"))
        if mode == "fluorescence":
            presets = [
                (self._t("preset_fluoro_3x4"), "standard_3x4"),
                (self._t("preset_fluoro_3x6"), "standard_3x6"),
                (self._t("preset_fluoro_boxed_3x5"), "boxed_3x5"),
                (self._t("preset_fluoro_dual_2x4"), "dual_2x4"),
            ]
        else:
            presets = [
                (self._t("preset_flow_bold_2x4"), "bold_2x4"),
                (self._t("preset_flow_journal_3x4"), "journal_3x4"),
                (self._t("preset_flow_bold_2x6"), "bold_2x6"),
            ]
        for label, key in presets:
            b = QPushButton(label)
            b.setObjectName("PresetBtn")
            b.clicked.connect(lambda _=False, k=key: self._apply_preset(k, confirm=True))
            v1.addWidget(b)

        rc_grid = QGridLayout()
        rc_grid.setSpacing(6)
        max_rows = 8 if mode == "fluorescence" else 6
        max_cols = 12 if mode == "fluorescence" else 10

        self._sp_rows = NumericStepper(1, max_rows, int(st["rows"]), 1)
        self._sp_cols = NumericStepper(1, max_cols, int(st["cols"]), 1)
        self._sp_rows.valueChanged.connect(
            lambda val: self._set_grid_size(val, self._sp_cols.value() if self._sp_cols else int(st["cols"]))
        )
        self._sp_cols.valueChanged.connect(
            lambda val: self._set_grid_size(self._sp_rows.value() if self._sp_rows else int(st["rows"]), val)
        )

        rc_grid.addWidget(QLabel(self._t("lbl_rows")), 0, 0)
        rc_grid.addWidget(self._sp_rows, 0, 1)
        rc_grid.addWidget(QLabel(self._t("lbl_cols")), 1, 0)
        rc_grid.addWidget(self._sp_cols, 1, 1)
        rc_grid.setColumnStretch(2, 1)
        v1.addLayout(rc_grid)
        self.inspector_layout.addWidget(c1)

        # === STEP 2: Cell Size & Spacing ===
        c2, v2 = self._make_step_card(self._t("step2_title"))
        g2 = QGridLayout()
        g2.setSpacing(6)

        def add_stepper(row: int, col: int, text: str, field: str, lo: int, hi: int, step: int = 2):
            g2.addWidget(QLabel(text), row, col * 2)
            sp = NumericStepper(lo, hi, int(st.get(field, lo)), step)
            sp.valueChanged.connect(lambda val, f=field: self._update_field(f, val))
            g2.addWidget(sp, row, col * 2 + 1)

        add_stepper(0, 0, self._t("lbl_cell_w"), "cell_w", 90, 360, 5)
        add_stepper(0, 1, self._t("lbl_cell_h"), "cell_h", 90, 360, 5)
        add_stepper(1, 0, self._t("lbl_col_gap"), "col_gap", 0, 60, 2)
        add_stepper(1, 1, self._t("lbl_row_gap"), "row_gap", 0, 80, 2)
        v2.addLayout(g2)
        self.inspector_layout.addWidget(c2)

        # === STEP 3: Labels, Alignment & Mode-Specific Options ===
        c3, v3 = self._make_step_card(self._t("step3_title"))

        # Column headers container (dynamically updated in-place)
        lbl_col_hint = QLabel(self._t("lbl_col_headers_hint"))
        lbl_col_hint.setWordWrap(True)
        v3.addWidget(lbl_col_hint)
        col_box = QWidget()
        self._col_labels_layout = QGridLayout(col_box)
        self._col_labels_layout.setContentsMargins(0, 0, 0, 0)
        self._col_labels_layout.setSpacing(4)
        v3.addWidget(col_box)
        self._rebuild_col_labels_section()

        if mode == "fluorescence":
            # Dynamic row channel labels + colors
            row_box = QWidget()
            self._row_settings_layout = QVBoxLayout(row_box)
            self._row_settings_layout.setContentsMargins(0, 0, 0, 0)
            self._row_settings_layout.setSpacing(5)
            v3.addWidget(row_box)
            self._rebuild_row_settings_section()

            form = QFormLayout()
            form.setSpacing(6)
            cmb_style = QComboBox()
            cmb_style.addItem(self._t("style_plain"), "plain")
            cmb_style.addItem(self._t("style_boxed"), "boxed")
            cmb_style.setCurrentIndex(1 if st.get("label_style") == "boxed" else 0)
            cmb_style.currentIndexChanged.connect(lambda i: self._update_field("label_style", cmb_style.itemData(i)))
            form.addRow(self._t("lbl_label_style"), cmb_style)

            cmb_scale = QComboBox()
            cmb_scale.addItem(self._t("scale_last_cell"), "last_cell")
            cmb_scale.addItem(self._t("scale_all_cells"), "all_cells")
            cmb_scale.addItem(self._t("scale_none"), "none")
            idx_s = {"last_cell": 0, "all_cells": 1, "none": 2}.get(st.get("scale_mode", "last_cell"), 0)
            cmb_scale.setCurrentIndex(idx_s)
            cmb_scale.currentIndexChanged.connect(lambda i: self._update_field("scale_mode", cmb_scale.itemData(i)))
            form.addRow(self._t("lbl_scale_bar"), cmb_scale)

            ed_scale = QLineEdit(st.get("scale_text", "100 μm"))
            ed_scale.textChanged.connect(lambda val: self._update_field("scale_text", val))
            form.addRow(self._t("lbl_scale_text"), ed_scale)

            ed_panel = QLineEdit(st.get("panel_letter", ""))
            ed_panel.setPlaceholderText(self._t("ph_panel_letter"))
            ed_panel.textChanged.connect(lambda val: self._update_field("panel_letter", val))
            form.addRow(self._t("lbl_panel_letter"), ed_panel)

            sp_fs = NumericStepper(10, 32, int(st.get("col_font_size", 16)), 1)
            sp_fs.valueChanged.connect(self._update_fluoro_fontsize)
            form.addRow(self._t("lbl_font_size"), sp_fs)
            v3.addLayout(form)

        else:  # FLOW CYTOMETRY
            form = QFormLayout()
            form.setSpacing(6)
            cmb_arrow = QComboBox()
            cmb_arrow.addItem(self._t("arrow_bold"), "bold")
            cmb_arrow.addItem(self._t("arrow_thin"), "thin")
            cmb_arrow.setCurrentIndex(1 if st.get("arrow_style") == "thin" else 0)
            cmb_arrow.currentIndexChanged.connect(lambda i: self._update_field("arrow_style", cmb_arrow.itemData(i)))
            form.addRow(self._t("lbl_arrow_style"), cmb_arrow)

            sp_cfs = NumericStepper(10, 28, int(st.get("col_font_size", 16)), 1)
            sp_cfs.valueChanged.connect(lambda val: self._update_field("col_font_size", val))
            form.addRow(self._t("lbl_header_font"), sp_cfs)

            sp_afs = NumericStepper(10, 26, int(st.get("axis_font_size", 15)), 1)
            sp_afs.valueChanged.connect(lambda val: self._update_field("axis_font_size", val))
            form.addRow(self._t("lbl_axis_font"), sp_afs)
            v3.addLayout(form)

            chk_col = QCheckBox(self._t("chk_show_col_headers"))
            chk_col.setChecked(bool(st.get("show_col_headers", True)))
            chk_col.toggled.connect(lambda val: self._update_field("show_col_headers", val))
            v3.addWidget(chk_col)

            chk_gate = QCheckBox(self._t("chk_show_gating"))
            chk_gate.setChecked(bool(st.get("show_gating_header", False)))
            chk_gate.toggled.connect(lambda val: self._update_field("show_gating_header", val))
            v3.addWidget(chk_gate)

            chk_right = QCheckBox(self._t("chk_show_right_label"))
            chk_right.setChecked(bool(st.get("show_right_label", False)))
            chk_right.toggled.connect(lambda val: self._update_field("show_right_label", val))
            v3.addWidget(chk_right)

            chk_quad = QCheckBox(self._t("chk_show_quad"))
            chk_quad.setChecked(bool(st.get("show_quad_overlay", True)))
            chk_quad.toggled.connect(lambda val: self._update_field("show_quad_overlay", val))
            v3.addWidget(chk_quad)

            # Dynamic per-row axis/gating settings
            row_box = QWidget()
            self._row_settings_layout = QVBoxLayout(row_box)
            self._row_settings_layout.setContentsMargins(0, 0, 0, 0)
            self._row_settings_layout.setSpacing(5)
            v3.addWidget(row_box)
            self._rebuild_row_settings_section()

        self.inspector_layout.addWidget(c3)

        # === STEP 4: Export Office Editable Objects ===
        c4, v4 = self._make_step_card(self._t("step4_title"))
        b_pptx = QPushButton(self._t("btn_export_pptx_full"))
        b_pptx.setObjectName("PrimaryBtn")
        b_pptx.clicked.connect(self._export_pptx)
        v4.addWidget(b_pptx)

        b_clip = QPushButton(self._t("btn_copy_clip_full"))
        b_clip.clicked.connect(self._copy_office_clipboard)
        v4.addWidget(b_clip)

        ex_row = QHBoxLayout()
        b_png = QPushButton(self._t("btn_export_png"))
        b_png.clicked.connect(self._export_png)
        b_svg = QPushButton(self._t("btn_export_svg"))
        b_svg.clicked.connect(self._export_svg)
        ex_row.addWidget(b_png)
        ex_row.addWidget(b_svg)
        v4.addLayout(ex_row)

        self.inspector_layout.addWidget(c4)
        self.inspector_layout.addStretch(1)
        self.inspector_scroll.setWidget(self.inspector_body)
        self._building_inspector = False

    # ------------------------------------------------------------------
    # Undo / Redo & Recovery Notification
    # ------------------------------------------------------------------
    def _notify_memory_recovery(self) -> None:
        bp = self.store.recovery_backup_path
        if bp is None:
            return
        QMessageBox.warning(
            self,
            self._t("dlg_memory_corrupt_title"),
            self._t("dlg_memory_corrupt_msg", backup_path=str(bp)),
        )

    def _snapshot_active_project(self) -> Dict[str, Any]:
        proj = self.store.active_project()
        return copy.deepcopy({
            "mode": proj["mode"],
            "fluorescence": proj["fluorescence"],
            "flow": proj["flow"],
        })

    def _push_undo(self, coalesce_key: Optional[str] = None) -> None:
        if self._building_inspector:
            return
        now = time.monotonic()
        if (
            coalesce_key is not None
            and coalesce_key == self._last_undo_coalesce_key
            and (now - self._last_undo_coalesce_ts) < 2.0
        ):
            self._last_undo_coalesce_ts = now
            return
        self._last_undo_coalesce_key = coalesce_key
        self._last_undo_coalesce_ts = now

        pid = self.store.active_project()["id"]
        stack = self._undo_stacks.setdefault(pid, [])
        stack.append(self._snapshot_active_project())
        if len(stack) > self._max_undo_depth:
            del stack[: len(stack) - self._max_undo_depth]
        self._redo_stacks[pid] = []
        self._sync_undo_actions()

    def _sync_undo_actions(self) -> None:
        pid = self.store.active_project()["id"]
        can_undo = bool(self._undo_stacks.get(pid))
        can_redo = bool(self._redo_stacks.get(pid))
        if hasattr(self, "btn_undo"):
            self.btn_undo.setEnabled(can_undo)
            self.btn_redo.setEnabled(can_redo)
        if hasattr(self, "act_undo"):
            self.act_undo.setEnabled(True)  # keep enabled so Ctrl+Z works inside QLineEdit too
            self.act_redo.setEnabled(True)

    def _undo(self) -> None:
        fw = QApplication.focusWidget()
        if isinstance(fw, QLineEdit) and fw.isUndoAvailable():
            fw.undo()
            return
        pid = self.store.active_project()["id"]
        stack = self._undo_stacks.get(pid)
        if not stack:
            return
        self._redo_stacks.setdefault(pid, []).append(self._snapshot_active_project())
        snap = stack.pop()
        proj = self.store.active_project()
        proj["mode"] = snap["mode"]
        proj["fluorescence"] = snap["fluorescence"]
        proj["flow"] = snap["flow"]
        self._last_undo_coalesce_key = None
        self._refresh_project_list()
        self._load_active_project_into_ui()
        self._sync_undo_actions()
        self._schedule_save()
        self._show_status(self._t("status_undone"))

    def _redo(self) -> None:
        fw = QApplication.focusWidget()
        if isinstance(fw, QLineEdit) and fw.isRedoAvailable():
            fw.redo()
            return
        pid = self.store.active_project()["id"]
        stack = self._redo_stacks.get(pid)
        if not stack:
            return
        self._undo_stacks.setdefault(pid, []).append(self._snapshot_active_project())
        snap = stack.pop()
        proj = self.store.active_project()
        proj["mode"] = snap["mode"]
        proj["fluorescence"] = snap["fluorescence"]
        proj["flow"] = snap["flow"]
        self._last_undo_coalesce_key = None
        self._refresh_project_list()
        self._load_active_project_into_ui()
        self._sync_undo_actions()
        self._schedule_save()
        self._show_status(self._t("status_redone"))

    # ------------------------------------------------------------------
    # State Updates & Persistence
    # ------------------------------------------------------------------
    def _schedule_save(self) -> None:
        self.store.mark_dirty()
        self.lbl_save.setText(self._t("save_saving"))
        self._save_timer.start()

    def _flush_save(self) -> None:
        try:
            ts = self.store.save()
        except Exception as e:
            self._show_status(self._t("status_save_failed", err=e))
            return
        self._last_saved_ts = ts
        self.lbl_save.setText(self._t("save_saved_at", ts=ts))
        if self.store.last_save_merged_external or self.store.last_save_conflicts:
            self._refresh_project_list()
        if self.store.last_save_conflicts:
            names = ", ".join(self.store.last_save_conflicts)
            self._show_status(self._t("status_conflict_saved", names=names))
            if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
                QMessageBox.warning(
                    self,
                    self._t("dlg_conflict_title"),
                    self._t("dlg_conflict_msg", names=names),
                )

    def _on_canvas_state_changed(self) -> None:
        self._schedule_save()

    def _show_status(self, msg: str) -> None:
        self.statusBar().showMessage(msg, 4500)

    def _toggle_sidebar(self) -> None:
        self.sidebar.setVisible(not self.sidebar.isVisible())

    def _refresh_project_list(self) -> None:
        self.project_list.blockSignals(True)
        self.project_list.clear()
        active_id = self.store.active_project()["id"]
        sel_row = 0
        for i, p in enumerate(self.store.projects):
            badge = self._t("badge_fluoro") if p.get("mode") == "fluorescence" else self._t("badge_flow")
            item = QListWidgetItem(f"{badge}  {p['name']}\n       {p.get('updated_at', '')}")
            item.setData(Qt.ItemDataRole.UserRole, p["id"])
            self.project_list.addItem(item)
            if p["id"] == active_id:
                sel_row = i
        self.project_list.setCurrentRow(sel_row)
        self.project_list.blockSignals(False)

    def _load_active_project_into_ui(self) -> None:
        mode = self._active_mode()
        self.btn_mode_fluoro.setProperty("active", mode == "fluorescence")
        self.btn_mode_flow.setProperty("active", mode == "flow")
        for b in (self.btn_mode_fluoro, self.btn_mode_flow):
            b.style().unpolish(b)
            b.style().polish(b)
        self.canvas.set_model(mode, self._active_state())
        self._rebuild_inspector()
        self._sync_undo_actions()

    def _switch_mode(self, mode: str) -> None:
        proj = self.store.active_project()
        if proj.get("mode") == mode:
            return
        self._push_undo()
        proj["mode"] = mode
        self._refresh_project_list()
        self._load_active_project_into_ui()
        self._schedule_save()
        self._show_status(
            self._t("status_switched_fluoro") if mode == "fluorescence" else self._t("status_switched_flow")
        )

    def _on_project_selected(self, row: int) -> None:
        if row < 0 or row >= len(self.store.projects):
            return
        pid = self.project_list.item(row).data(Qt.ItemDataRole.UserRole)
        self.store.set_active(pid)
        self._load_active_project_into_ui()
        self._schedule_save()

    def _add_project(self) -> None:
        mode = self._active_mode()
        mode_short = self._t("mode_short_fluoro") if mode == "fluorescence" else self._t("mode_short_flow")
        default_name = self._t("new_proj_default_name", n=len(self.store.projects) + 1, mode=mode_short)
        name, ok = QInputDialog.getText(
            self, self._t("dlg_new_proj_title"), self._t("dlg_new_proj_label"), text=default_name
        )
        if not ok or not name.strip():
            return
        self.store.add_project(name.strip(), mode)
        self._refresh_project_list()
        self._load_active_project_into_ui()
        self._show_status(self._t("status_created_proj", name=name.strip()))

    def _duplicate_project(self) -> None:
        p = self.store.duplicate_active(copy_suffix=self._t("copy_suffix"))
        self._refresh_project_list()
        self._load_active_project_into_ui()
        self._show_status(self._t("status_duplicated_proj", name=p["name"]))

    def _rename_project(self) -> None:
        cur = self.store.active_project()["name"]
        name, ok = QInputDialog.getText(
            self, self._t("dlg_rename_title"), self._t("dlg_rename_label"), text=cur
        )
        if not ok or not name.strip():
            return
        self.store.rename_active(name.strip())
        self._refresh_project_list()

    def _delete_project(self) -> None:
        if len(self.store.projects) <= 1:
            QMessageBox.information(self, self._t("dlg_cannot_delete_title"), self._t("dlg_cannot_delete_msg"))
            return
        ans = QMessageBox.question(
            self,
            self._t("dlg_delete_title"),
            self._t("dlg_delete_msg", name=self.store.active_project()["name"]),
        )
        if ans == QMessageBox.StandardButton.Yes:
            self.store.delete_active()
            self._refresh_project_list()
            self._load_active_project_into_ui()

    def _format_image_issues(self, issues: List[Dict[str, Any]]) -> str:
        lines: List[str] = []
        for item in issues[:8]:
            key = item.get("key", "")
            r_idx = item.get("r")
            c_idx = item.get("c")
            if r_idx is not None and c_idx is not None:
                slot = f"Row {int(r_idx) + 1}, Col {int(c_idx) + 1}"
            else:
                slot = key
            fname = os.path.basename(item.get("path", "")) or item.get("path", "")
            reason_key = "issue_reason_missing" if item.get("reason", "missing") == "missing" else "issue_reason_corrupt"
            lines.append(f"• {slot}: {fname} ({self._t(reason_key)})")
        if len(issues) > 8:
            lines.append(f"• ... (+{len(issues) - 8})")
        return "\n".join(lines)

    def _confirm_export_if_broken_images(self, check_both_modes: bool = False) -> bool:
        """Check for missing/corrupt images before exporting; ask user confirmation if any exist."""
        issues: List[Dict[str, Any]] = []
        if check_both_modes:
            proj = self.store.active_project()
            for m in ("fluorescence", "flow"):
                issues.extend(inspect_invalid_images(m, proj[m], self.cache))
        else:
            issues = inspect_invalid_images(self._active_mode(), self._active_state(), self.cache)
        if not issues:
            return True
        ans = QMessageBox.warning(
            self,
            self._t("dlg_missing_export_title"),
            self._t(
                "dlg_missing_export_msg",
                count=len(issues),
                details=self._format_image_issues(issues),
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        return ans == QMessageBox.StandardButton.Yes

    def _export_project_file(self) -> None:
        if not self._confirm_export_if_broken_images(check_both_modes=True):
            return
        name = _safe_filename(self.store.active_project()["name"])
        path, _ = QFileDialog.getSaveFileName(
            self, self._t("dlg_export_proj_title"), f"{name}.bfproj", self._t("filter_bfproj")
        )
        if not path:
            return
        try:
            info = self.store.export_project(path)
        except Exception as e:
            QMessageBox.critical(
                self, self._t("dlg_export_fail_title"), self._t("dlg_export_proj_fail_msg", err=e)
            )
            return
        emb_cnt = int((info or {}).get("embedded_count", 0))
        if emb_cnt > 0:
            self._show_status(
                self._t("status_exported_proj_embedded", count=emb_cnt, name=os.path.basename(path))
            )
        else:
            self._show_status(self._t("status_exported_proj", name=os.path.basename(path)))

    def _import_project_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, self._t("dlg_import_proj_title"), "", self._t("filter_bfproj_import")
        )
        if path:
            try:
                p = self.store.import_project(path)
                self._refresh_project_list()
                self._load_active_project_into_ui()
                self._show_status(self._t("status_imported_proj", name=p["name"]))
                if self.store.last_import_missing:
                    missing = [
                        {
                            "key": m["key"],
                            "r": int(m["key"].split(",")[0]) if "," in m["key"] and m["key"].split(",")[0].isdigit() else None,
                            "c": int(m["key"].split(",")[1]) if "," in m["key"] and m["key"].split(",")[1].isdigit() else None,
                            "path": m["path"],
                            "reason": "missing",
                        }
                        for m in self.store.last_import_missing
                    ]
                    QMessageBox.warning(
                        self,
                        self._t("dlg_import_missing_title"),
                        self._t(
                            "dlg_import_missing_msg",
                            name=p["name"],
                            count=len(missing),
                            details=self._format_image_issues(missing),
                        ),
                    )
            except Exception as e:
                QMessageBox.warning(
                    self, self._t("dlg_import_fail_title"), self._t("dlg_import_fail_msg", err=e)
                )

    def _apply_preset(self, preset_key: str, confirm: bool = False, keep_custom: bool = False) -> None:
        proj = self.store.active_project()
        mode = self._active_mode()
        old_st = self._active_state()

        if confirm and has_custom_preset_content(mode, old_st):
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Question)
            box.setWindowTitle(self._t("dlg_preset_title"))
            box.setText(self._t("dlg_preset_msg"))
            btn_keep = box.addButton(self._t("btn_preset_keep"), QMessageBox.ButtonRole.AcceptRole)
            btn_reset = box.addButton(self._t("btn_preset_reset"), QMessageBox.ButtonRole.DestructiveRole)
            btn_cancel = box.addButton(self._t("btn_cancel"), QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(btn_keep)
            box.exec()
            clicked = box.clickedButton()
            if clicked == btn_cancel or clicked is None:
                return
            keep_custom = clicked == btn_keep

        self._push_undo()
        old_images = dict(old_st.get("images", {}))
        if mode == "fluorescence":
            new_st = make_fluoro_state(preset_key)
            new_st["images"] = old_images
            if keep_custom:
                new_st["col_labels"] = list(old_st.get("col_labels", []))
                new_st["row_labels"] = list(old_st.get("row_labels", []))
                new_st["row_colors"] = list(old_st.get("row_colors", []))
                new_st["panel_letter"] = old_st.get("panel_letter", "")
                new_st["scale_text"] = old_st.get("scale_text", new_st["scale_text"])
                new_st = normalize_fluoro_state(new_st)
            proj["fluorescence"] = new_st
        else:
            new_st = make_flow_state(preset_key)
            new_st["images"] = old_images
            if keep_custom:
                new_st["col_labels"] = list(old_st.get("col_labels", []))
                new_st["row_configs"] = copy.deepcopy(old_st.get("row_configs", []))
                new_st["quad_values"] = copy.deepcopy(old_st.get("quad_values", {}))
                new_st = normalize_flow_state(new_st)
            proj["flow"] = new_st

        self._load_active_project_into_ui()
        self._schedule_save()
        self._show_status(
            self._t("status_applied_preset_kept") if keep_custom else self._t("status_applied_preset")
        )

    def _set_grid_size(self, rows: int, cols: int) -> None:
        if self._building_inspector:
            return
        self._push_undo("grid_size")
        st = self._active_state()
        st["rows"] = rows
        st["cols"] = cols
        if self._active_mode() == "fluorescence":
            normalize_fluoro_state(st)
        else:
            normalize_flow_state(st)
        self.canvas.refresh_layout()
        self._building_inspector = True
        try:
            self._rebuild_col_labels_section()
            self._rebuild_row_settings_section()
        finally:
            self._building_inspector = False
        self._schedule_save()

    def _update_field(self, field: str, value: Any) -> None:
        if self._building_inspector:
            return
        self._push_undo(f"field:{field}")
        st = self._active_state()
        st[field] = value
        self.canvas.refresh_layout()
        if field in ("show_gating_header", "show_right_label"):
            self._building_inspector = True
            try:
                self._rebuild_row_settings_section()
            finally:
                self._building_inspector = False
        self._schedule_save()

    def _update_fluoro_fontsize(self, val: int) -> None:
        if self._building_inspector:
            return
        self._push_undo("fluoro_fontsize")
        st = self._active_state()
        st["col_font_size"] = val
        st["row_font_size"] = val
        self.canvas.refresh_layout()
        self._schedule_save()

    def _update_col_label(self, idx: int, val: str) -> None:
        if self._building_inspector:
            return
        self._push_undo(f"col_label:{idx}")
        st = self._active_state()
        if 0 <= idx < len(st["col_labels"]):
            st["col_labels"][idx] = val
            self.canvas.refresh_layout()
            self._schedule_save()

    def _update_row_label(self, idx: int, val: str) -> None:
        if self._building_inspector:
            return
        self._push_undo(f"row_label:{idx}")
        st = self._active_state()
        if 0 <= idx < len(st["row_labels"]):
            st["row_labels"][idx] = val
            self.canvas.refresh_layout()
            self._schedule_save()

    def _pick_row_color(self, idx: int) -> None:
        st = self._active_state()
        cur = QColor(st["row_colors"][idx])
        c = QColorDialog.getColor(cur, self, self._t("dlg_color_title"))
        if c.isValid():
            self._push_undo()
            st["row_colors"][idx] = c.name()
            self.canvas.update()
            self._building_inspector = True
            try:
                self._rebuild_row_settings_section()
            finally:
                self._building_inspector = False
            self._schedule_save()

    def _update_flow_row(self, idx: int, key: str, val: str) -> None:
        if self._building_inspector:
            return
        self._push_undo(f"flow_row:{idx}:{key}")
        st = self._active_state()
        if 0 <= idx < len(st["row_configs"]):
            st["row_configs"][idx][key] = val
            self.canvas.refresh_layout()
            self._schedule_save()

    def _on_zoom_changed(self, text: str) -> None:
        try:
            z = float(text.replace("%", "")) / 100.0
            self.canvas.set_zoom(z)
        except ValueError:
            pass

    def _batch_pick_images(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            self._t("dlg_batch_pick_title"),
            "",
            self._t("filter_images"),
        )
        if not files:
            return
        cells = self.canvas._layout_cache.get("cells", [])
        if not cells:
            return
        ordered = natural_sort_paths(files) if len(files) > 1 else files
        self.canvas.place_images_from_cell(cells[0], ordered, status_key="status_batch_images")

    def _clear_images(self, confirm: bool = False) -> None:
        st = self._active_state()
        existing = [v for v in st.get("images", {}).values() if v]
        if not existing:
            self._show_status(self._t("status_no_images_to_clear"))
            return
        if confirm:
            ans = QMessageBox.question(
                self,
                self._t("dlg_clear_images_title"),
                self._t("dlg_clear_images_msg", count=len(existing)),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
        self._push_undo()
        st["images"] = {}
        self.canvas.update()
        self._schedule_save()
        self._show_status(self._t("status_cleared_images"))

    # ------------------------------------------------------------------
    # Exporters (Editable PPTX, Office Clipboard, High-DPI PNG, SVG)
    # ------------------------------------------------------------------
    def _export_pptx(self) -> None:
        if not self._confirm_export_if_broken_images():
            return
        proj_name = _safe_filename(self.store.active_project()["name"])
        path, _ = QFileDialog.getSaveFileName(
            self,
            self._t("dlg_export_pptx_title"),
            f"{proj_name}.pptx",
            self._t("filter_pptx"),
        )
        if not path:
            return
        try:
            export_editable_pptx(self._active_mode(), self._active_state(), path)
            self._show_status(self._t("status_exported_pptx", name=os.path.basename(path)))
            QMessageBox.information(
                self,
                self._t("dlg_export_ok_title"),
                self._t("dlg_export_ok_msg", path=path),
            )
        except Exception as e:
            QMessageBox.critical(
                self, self._t("dlg_export_fail_title"), self._t("dlg_export_pptx_fail_msg", err=e)
            )

    def _copy_office_clipboard(self) -> None:
        """Copy both editable HTML table (for Word) and high-res PNG (for PPT/Keynote)."""
        if not self._confirm_export_if_broken_images():
            return
        mode = self._active_mode()
        st = self._active_state()
        rows, cols = int(st["rows"]), int(st["cols"])
        images = st.get("images", {})

        td_pad = max(2, int(st.get("col_gap", 10)) // 2)
        html_rows = []
        hdr_cells = ['<th style="border:none;"></th>'] + [
            f'<th style="border:none;text-align:center;font-family:Arial;font-size:11pt;font-weight:bold;padding:4px {td_pad}px;">{escape(st["col_labels"][c])}</th>'
            for c in range(cols)
        ]
        html_rows.append("<tr>" + "".join(hdr_cells) + "</tr>")

        for r in range(rows):
            if mode == "fluorescence":
                r_label = st["row_labels"][r]
                r_color = st["row_colors"][r]
            else:
                r_label = st["row_configs"][r].get("y_label", f"Row {r+1}")
                r_color = "#0F172A"
            row_cells = [
                f'<td style="border:none;text-align:right;vertical-align:middle;font-family:Arial;font-size:11pt;font-weight:bold;color:{r_color};padding:4px 8px;">{escape(r_label)}</td>'
            ]
            for c in range(cols):
                p = images.get(f"{r},{c}", "")
                cell_html = '<div style="width:140px;height:140px;background:#F1F5F9;border:1px solid #CBD5E1;"></div>'
                if p and os.path.isfile(p):
                    raw_img = load_qimage(p)
                    if not raw_img.isNull():
                        qi = raw_img.scaled(
                            360, 360, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                        )
                        buf = QBuffer()
                        buf.open(QIODevice.OpenModeFlag.WriteOnly)
                        if qi.save(buf, "PNG"):
                            b64 = base64.b64encode(bytes(buf.data())).decode("ascii")
                            if b64:
                                cell_html = f'<img src="data:image/png;base64,{b64}" width="140" />'
                row_cells.append(f'<td style="border:none;text-align:center;padding:{td_pad}px;">{cell_html}</td>')
            html_rows.append("<tr>" + "".join(row_cells) + "</tr>")

        html = (
            "<html><body>"
            '<table style="border-collapse:collapse;background:#FFFFFF;">'
            + "".join(html_rows)
            + "</table></body></html>"
        )

        img = render_to_qimage(mode, st, self.cache, scale=3.0, dpi=300)
        mime = QMimeData()
        mime.setHtml(html)
        mime.setImageData(img)
        QApplication.clipboard().setMimeData(mime)
        self._show_status(self._t("status_copied_clipboard"))

    def _export_png(self) -> None:
        if not self._confirm_export_if_broken_images():
            return
        proj_name = _safe_filename(self.store.active_project()["name"])
        path, _ = QFileDialog.getSaveFileName(
            self, self._t("dlg_export_png_title"), f"{proj_name}.png", self._t("filter_png")
        )
        if not path:
            return
        img = render_to_qimage(self._active_mode(), self._active_state(), self.cache, scale=4.0, dpi=300)
        if not img.save(path, "PNG"):
            QMessageBox.critical(
                self, self._t("dlg_export_fail_title"), self._t("dlg_export_png_fail_msg", path=path)
            )
            return
        self._show_status(self._t("status_exported_png", name=os.path.basename(path)))

    def _export_svg(self) -> None:
        if not self._confirm_export_if_broken_images():
            return
        proj_name = _safe_filename(self.store.active_project()["name"])
        path, _ = QFileDialog.getSaveFileName(
            self, self._t("dlg_export_svg_title"), f"{proj_name}.svg", self._t("filter_svg")
        )
        if not path:
            return
        try:
            layout = compute_layout(self._active_mode(), self._active_state())
            buf = QBuffer()
            if not buf.open(QIODevice.OpenModeFlag.WriteOnly):
                raise OSError("Could not open SVG buffer")
            gen = QSvgGenerator()
            gen.setOutputDevice(buf)
            gen.setSize(QSize(int(layout["width"]), int(layout["height"])))
            gen.setViewBox(QRectF(0, 0, layout["width"], layout["height"]))
            painter = QPainter()
            if not painter.begin(gen):
                raise OSError("Could not initialize SVG painter")
            try:
                render_figure(painter, self._active_mode(), self._active_state(), self.cache, show_placeholders=False)
            finally:
                ended = painter.end()
            del painter, gen
            buf.close()
            svg_bytes = bytes(buf.data())
            if not ended or not svg_bytes:
                raise OSError("Generated SVG content is empty")
            Path(path).write_bytes(svg_bytes)
        except Exception as e:
            QMessageBox.critical(
                self,
                self._t("dlg_export_fail_title"),
                self._t("dlg_export_svg_fail_msg", path=path, err=e),
            )
            return
        self._show_status(self._t("status_exported_svg", name=os.path.basename(path)))

    def closeEvent(self, event) -> None:
        try:
            self.store.save()
        except Exception:
            pass
        super().closeEvent(event)
