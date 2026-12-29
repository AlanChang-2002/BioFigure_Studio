<p align="center">
  <img src="icon.png" alt="BioFigure Studio 图标" width="108" />
</p>

<h1 align="center">BioFigure Studio</h1>

<p align="center">
  <strong>让生物医学研究者轻松排好荧光显微拼图与流式细胞图版——不再一张一张手动对齐。</strong>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="#下载可执行文件"><strong>下载可执行文件</strong></a> ·
  <a href="#四步骤快速上手">四步骤快速上手</a> ·
  <a href="#从源码运行">从源码运行</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/GUI-PyQt6-41CD52?logo=qt&logoColor=white" alt="PyQt6" />
  <img src="https://img.shields.io/badge/Platform-macOS%20%7C%20Windows%20%7C%20Linux-64748B" alt="Platforms" />
  <img src="https://img.shields.io/badge/License-GPL--3.0-15803D" alt="GPL-3.0 License" />
</p>

---

**BioFigure Studio** 是一款专为生命科学与生物医学实验室打造的轻量原生桌面排版工具。把荧光显微或流式细胞图片拖入网格，几秒调好间距与标注，即可一键导出为**完全可编辑的 PowerPoint (`.pptx`) 独立对象**、Word 可编辑表格、300+ DPI 高清 PNG 或矢量 SVG——全程本地离线完成。

## 界面预览

### 荧光显微图像多通道拼图
![荧光图像拼图模式](docs/screenshots/fluorescence_zh_cn.png)

### 流式细胞仪排版（L 型坐标轴与象限百分比）
![流式细胞排版模式](docs/screenshots/flow_zh_cn.png)

---

## 核心亮点

- **荧光图像多通道拼图**：内置 `3×4`、`3×6`、`3×5 灰底标签盒`、`2×4` 等期刊版型；支持自定义行列数、彩色旋转通道标签、自动等比例裁切填满、图号（`A`/`B`/`C`）与比例尺设置。
- **流式细胞仪图表排版**：支持粗黑 L 型箭头与期刊细箭头、各行独立 X/Y 轴标签、Gating 标题与底线、右侧 `% of Parent` 标签、完整不裁切等比例缩放，以及右键编辑 UL/UR/LL/LR 象限百分比。
- **原生可编辑 Office 导出**：内置纯 Python 零依赖 OOXML 导出引擎（无需安装 `python-pptx`），导出 `.pptx` 后每张图片、文本框、旋转标签、比例尺、Gating 线与 L 型箭头均为独立可编辑对象；另支持复制为 Word 表格及导出 300+ DPI PNG / 矢量 SVG。
- **原生秒开与离线隐私**：纯 PyQt6 桌面应用、**100% 本地离线运行**（实验图片绝不上传云端）。自动保存项目设置于 `~/.biofigure_studio_memory.json`（支持 `.bfproj` 备份分享），并支持左上角 `🌐` 实时切换 5 种语言（简中 / 繁中 / EN / 日本語 / 한국어）。

---

## 四步骤快速上手

```text
① 选版型 / 自定义网格  →  ② 拖入图片到框格  →  ③ 调整间距与文字  →  ④ 导出可编辑 Office
```

1. **选择版型或自定义网格**：套用内置论文版型，或使用防误触微调按钮自定义行数与列数。
2. **拖入图片到框格**：从访达（Finder）/ 文件资源管理器直接拖拽单张或多张图片进入画布（多选时自动从左至右、从上至下填入），或点击“批量选图”。
3. **调整间距与文字**：微调单格宽高、水平/垂直间距、自动居中的分组标题、通道颜色、比例尺与象限百分比。
4. **导出可编辑 Office**：一键导出 `.pptx` 独立对象文件、复制到 Word / PowerPoint，或保存高清 PNG 与矢量 SVG。

---

## 下载可执行文件

直接前往 [**GitHub Releases**](https://github.com/AlanChang-2002/BioFigure_Studio/releases) 下载对应平台的免安装版本——**无需安装 Python**：

| 平台 | 文件名称 | 使用方式 |
| :--- | :--- | :--- |
| **Windows** *(单文件版)* | `BioFigure-Studio-Windows-x64.exe` | 下载后双击即可运行 |
| **Windows** *(秒开便携版)* | `BioFigure-Studio-Windows-x64-portable.zip` | 解压后运行 `BioFigure Studio.exe`（无需等待解压、秒开） |
| **macOS** *(Apple Silicon)* | `BioFigure-Studio-macOS-arm64.zip` | 解压后打开 `BioFigure Studio.app` |
| **Linux** *(便携 AppImage)* | `BioFigure-Studio-Linux-x86_64.AppImage` | 赋予执行权限（`chmod +x`）后直接运行 |
| **Linux** *(Ubuntu / Debian)* | `BioFigure-Studio-Linux-amd64.deb` | `sudo apt install ./BioFigure-Studio-Linux-amd64.deb` |

<details>
<summary><strong>首次打开提示“无法验证开发者”或“Windows 已保护你的电脑”？点击查看解决方法</strong></summary>

本软件完全开源且**纯本地离线运行**（不会上传任何图片或数据）。由于未付费购买 Apple / Microsoft 商业代码签名，系统首次打开时可能会显示一次性安全提示：

- **macOS**：点击 **完成（Done）** → 打开 **系统设置 → 隐私与安全性** → 滚动到底部点击 **仍要打开（Open Anyway）**（或在终端运行 `xattr -rd com.apple.quarantine "/Applications/BioFigure Studio.app"`）。
- **Windows**：点击 **更多信息（More info）** → **仍要运行（Run anyway）**。

</details>

---

## 从源码运行

需要 **Python 3.10 及以上**与 `PyQt6`（唯一的运行期依赖包）。

### Windows（下载 ZIP → 一键启动）

1. 安装 **Python 3.10 及以上**（安装时请勾选 **“Add python.exe to PATH”**）。
2. 在 GitHub 页面点击 **`Code` → `Download ZIP`** 下载并**完整解压**。
3. 双击文件夹中的 **`run_win.bat`**（首次运行会自动安装 `PyQt6`，之后无黑窗直接启动）。

### macOS / Linux / Windows（终端）

```bash
git clone https://github.com/AlanChang-2002/BioFigure_Studio.git
cd BioFigure_Studio

pip install -r requirements.txt
python main.py
```

也可以作为本地包安装后直接启动：

```bash
pip install -e .
biofigure-studio
```

---

## 项目结构与参与贡献

<details>
<summary><strong>展开查看项目目录结构</strong></summary>

```text
BioFigure_Studio/
├── main.py                        # PyQt6 主程序入口
├── make_icons.py                  # 高分辨率应用图标生成器 (PNG/ICO/ICNS)
├── biofigure_studio/
│   ├── __init__.py                # 版本信息
│   ├── i18n.py                    # 多语言引擎 (EN / 繁中 / 简中 / 日本語 / 한국어)
│   ├── models.py                  # 版型预设、状态规范化与本地 JSON 记忆库
│   ├── renderer.py                # 统一版面几何计算与 QPainter 渲染引擎
│   ├── canvas_widget.py           # 交互式拖拽画布与象限百分比编辑对话框
│   ├── pptx_exporter.py           # 纯 Python 零依赖 OOXML (.pptx) 导出器
│   └── main_window.py             # 三栏四步骤极简白底主窗口
├── docs/screenshots/              # 界面预览截图
├── run_win.bat                    # Windows 一键启动脚本（下载 ZIP 解压即可运行）
├── requirements.txt               # 依赖包清单 (PyQt6)
├── pyproject.toml                 # Python 打包配置
├── README*.md                     # 多语言说明文档 (EN / 繁中 / 简中 / JA / KO)
├── CONTRIBUTING.md                # 贡献与新增语言翻译指南
├── CHANGELOG.md                   # 版本更新记录
└── LICENSE                        # GNU GPL-3.0 开源许可证
```

</details>

- **参与贡献与新增翻译**：欢迎提交 Issue、Pull Request 或新增语言——扩展界面语言只需编辑 [`biofigure_studio/i18n.py`](biofigure_studio/i18n.py)，详见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。
- **维护者**：[AlanChang-2002](https://github.com/AlanChang-2002)
- **许可协议**：[GNU General Public License v3.0 (GPL-3.0)](LICENSE)（与 PyQt6 完全兼容）。

---

*本项目在 AI 辅助下开发完成（Developed with AI assistance）。*
