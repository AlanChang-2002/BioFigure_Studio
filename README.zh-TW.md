<p align="center">
  <img src="icon.png" alt="BioFigure Studio 圖示" width="108" />
</p>

<h1 align="center">BioFigure Studio</h1>

<p align="center">
  <strong>讓生醫研究者輕鬆排好螢光顯微拼圖與流式細胞圖版——不必再一張一張手動對齊。</strong>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="#下載執行檔"><strong>下載執行檔</strong></a> ·
  <a href="#四步驟快速上手">四步驟快速上手</a> ·
  <a href="#從原始碼執行">從原始碼執行</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/GUI-PyQt6-41CD52?logo=qt&logoColor=white" alt="PyQt6" />
  <img src="https://img.shields.io/badge/Platform-macOS%20%7C%20Windows%20%7C%20Linux-64748B" alt="Platforms" />
  <img src="https://img.shields.io/badge/License-GPL--3.0-15803D" alt="GPL-3.0 License" />
</p>

---

**BioFigure Studio** 是一款專為生命科學與生醫實驗室打造的輕量原生桌面排版工具。把螢光顯微或流式細胞圖片拖進格線、幾秒調好間距與標註，即可一鍵匯出為**完全可編輯的 PowerPoint (`.pptx`) 獨立物件**、Word 可編輯表格、300+ DPI 高解析 PNG 或向量 SVG——全程本機離線完成。

## 介面預覽

### 螢光顯微影像多通道拼圖
![螢光影像拼圖模式](docs/screenshots/fluorescence_zh_tw.png)

### 流式細胞儀排版（L 型座標軸與象限百分比）
![流式細胞排版模式](docs/screenshots/flow_zh_tw.png)

---

## 核心亮點

- **螢光影像多通道拼圖**：內建 `3×4`、`3×6`、`3×5 灰底標籤盒`、`2×4` 等論文版型；支援自訂列欄數、彩色旋轉通道標籤、自動等比例裁切填滿、圖號（`A`/`B`/`C`）與比例尺設定。
- **流式細胞儀圖表排版**：支援粗黑 L 型箭頭與期刊細箭頭、各排獨立 X/Y 軸標籤、Gating 標題與底線、右側 `% of Parent` 標籤、完整不裁切等比例縮放，以及右鍵編輯 UL/UR/LL/LR 象限百分比。
- **原生可編輯 Office 匯出**：內建純 Python 零相依 OOXML 匯出引擎（無須安裝 `python-pptx`），匯出 `.pptx` 後每張圖片、文字框、旋轉標籤、比例尺、Gating 線與 L 型箭頭皆為獨立可編輯物件；另支援複製為 Word 表格及匯出 300+ DPI PNG / 向量 SVG。
- **原生秒開與離線隱私**：純 PyQt6 桌面程式、**100% 本機離線運行**（實驗圖片絕不上傳雲端）。自動保存專案設定於 `~/.biofigure_studio_memory.json`（支援 `.bfproj` 備份分享），並提供左上角 `🌐` 即時切換 5 國語言（繁中 / EN / 简中 / 日本語 / 한국어）。

---

## 四步驟快速上手

```text
① 選版型 / 自訂格線  →  ② 拖曳照片進框框  →  ③ 調整間距與文字  →  ④ 輸出可編輯 Office
```

1. **選擇版型或自訂格線**：套用內建論文版型，或使用防誤觸微調按鈕自訂列數與欄數。
2. **拖曳照片進框框**：從 Finder / 檔案總管直接拖曳單張或多張圖片進畫布（多選時自動由左至右、由上至下填入），或點擊「批次選圖」。
3. **調整間距與文字**：微調單格寬高、水平/垂直間距、自動置中的組別標題、通道顏色、比例尺與象限百分比。
4. **輸出可編輯 Office**：一鍵匯出 `.pptx` 獨立物件檔、複製到 Word / PowerPoint，或儲存高解析 PNG 與向量 SVG。

---

## 下載執行檔

直接前往 [**GitHub Releases**](https://github.com/AlanChang-2002/BioFigure_Studio/releases) 下載對應系統的免安裝版本——**無須安裝 Python**：

| 平台 | 檔案名稱 | 使用方式 |
| :--- | :--- | :--- |
| **Windows** *(單檔版)* | `BioFigure-Studio-Windows-x64.exe` | 下載後雙擊即可開啟 |
| **Windows** *(秒開免安裝版)* | `BioFigure-Studio-Windows-x64-portable.zip` | 解壓後執行 `BioFigure Studio.exe`（免等待解壓、秒開） |
| **macOS** *(Apple Silicon)* | `BioFigure-Studio-macOS-arm64.zip` | 解壓縮後開啟 `BioFigure Studio.app` |
| **Linux** *(免安裝 AppImage)* | `BioFigure-Studio-Linux-x86_64.AppImage` | 加上執行權限（`chmod +x`）後直接執行 |
| **Linux** *(Ubuntu / Debian)* | `BioFigure-Studio-Linux-amd64.deb` | `sudo apt install ./BioFigure-Studio-Linux-amd64.deb` |

<details>
<summary><strong>首次開啟出現「無法驗證開發者」或「Windows 已保護您的電腦」？點此查看解法</strong></summary>

本軟體完全開源且**純本機離線執行**（不會上傳任何圖片或資料）。因未付費購買 Apple / Microsoft 商業簽章，系統首次開啟可能會顯示一次性的安全提示：

- **macOS**：點擊 **完成（Done）** → 開啟 **系統設定 → 隱私權與安全性** → 拉到最下方點 **仍要打開（Open Anyway）**（或在終端機執行 `xattr -rd com.apple.quarantine "/Applications/BioFigure Studio.app"`）。
- **Windows**：點擊 **其他資訊（More info）** → **仍要執行（Run anyway）**。

</details>

---

## 從原始碼執行

需要 **Python 3.10 以上**與 `PyQt6`（唯一的執行期相依套件）。

### Windows（下載 ZIP → 一鍵啟動）

1. 安裝 **Python 3.10 以上**（安裝時請勾選 **「Add python.exe to PATH」**）。
2. 在 GitHub 頁面點擊 **`Code` → `Download ZIP`** 下載並**完整解壓縮**。
3. 雙擊資料夾內的 **`run_win.bat`**（首次會自動安裝 `PyQt6`，之後無黑窗直接啟動）。

### macOS / Linux / Windows（終端機）

```bash
git clone https://github.com/AlanChang-2002/BioFigure_Studio.git
cd BioFigure_Studio

pip install -r requirements.txt
python main.py
```

也可以以本地套件安裝後直接啟動：

```bash
pip install -e .
biofigure-studio
```

---

## 專案架構與參與貢獻

<details>
<summary><strong>展開查看專案目錄結構</strong></summary>

```text
BioFigure_Studio/
├── main.py                        # PyQt6 主程式進入點
├── make_icons.py                  # 高解析度應用程式圖示產生器 (PNG/ICO/ICNS)
├── biofigure_studio/
│   ├── __init__.py                # 版本資訊
│   ├── i18n.py                    # 多國語言引擎 (EN / 繁中 / 简中 / 日本語 / 한국어)
│   ├── models.py                  # 版型預設值、狀態正規化與本機 JSON 記憶庫
│   ├── renderer.py                # 統一版面幾何計算與 QPainter 繪製引擎
│   ├── canvas_widget.py           # 互動式拖曳畫布與象限百分比編輯對話框
│   ├── pptx_exporter.py           # 純 Python 零相依 OOXML (.pptx) 匯出器
│   └── main_window.py             # 三欄四步驟極簡白底主視窗
├── docs/screenshots/              # 介面預覽截圖
├── run_win.bat                    # Windows 一鍵啟動腳本（下載 ZIP 解壓即可執行）
├── requirements.txt               # 相依套件清單 (PyQt6)
├── pyproject.toml                 # Python 套件設定檔
├── README*.md                     # 多國語言說明文件 (EN / 繁中 / 简中 / JA / KO)
├── CONTRIBUTING.md                # 開發與新增語言翻譯指南
├── CHANGELOG.md                   # 版本更新紀錄
└── LICENSE                        # GNU GPL-3.0 開源授權條款
```

</details>

- **參與貢獻與新增翻譯**：歡迎提交 Issue、PR 或新增語言——擴充介面語言只需編輯 [`biofigure_studio/i18n.py`](biofigure_studio/i18n.py)，詳見 [`CONTRIBUTING.md`](CONTRIBUTING.md)。
- **維護者**：[AlanChang-2002](https://github.com/AlanChang-2002)
- **授權條款**：[GNU General Public License v3.0 (GPL-3.0)](LICENSE)（與 PyQt6 完全相容）。

---

*本專案於 AI 輔助下開發完成（Developed with AI assistance）。*
