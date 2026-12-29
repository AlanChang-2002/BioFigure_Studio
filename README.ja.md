<p align="center">
  <img src="icon.png" alt="BioFigure Studio アイコン" width="108" />
</p>

<h1 align="center">BioFigure Studio</h1>

<p align="center">
  <strong>蛍光顕微鏡グリッド・フローサイトメトリー図版をきれいに自動整列——画像を 1 枚ずつ手動で合わせる手間をなくします。</strong>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="#ダウンロード"><strong>ダウンロード</strong></a> ·
  <a href="#4ステップワークフロー">4 ステップワークフロー</a> ·
  <a href="#ソースコードから実行">ソースコードから実行</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/GUI-PyQt6-41CD52?logo=qt&logoColor=white" alt="PyQt6" />
  <img src="https://img.shields.io/badge/Platform-macOS%20%7C%20Windows%20%7C%20Linux-64748B" alt="Platforms" />
  <img src="https://img.shields.io/badge/License-GPL--3.0-15803D" alt="GPL-3.0 License" />
</p>

---

**BioFigure Studio** は、生命科学・医学研究者のための軽量ネイティブデスクトップ図版レイアウトツールです。画像をドラッグ配置して余白やラベルを整えるだけで、**個別編集可能な PowerPoint (`.pptx`)**、Word 表、300+ DPI PNG、ベクター SVG として完全オフラインで出力できます。

## スクリーンショット

### 蛍光顕微鏡マルチチャンネルグリッド
![蛍光画像グリッドモード](docs/screenshots/fluorescence_ja.png)

### フローサイトメトリー図版（L 字軸矢印＋象限パーセント表示）
![フローサイトメトリーモード](docs/screenshots/flow_ja.png)

---

## 主な特徴

- **蛍光顕微鏡マルチチャンネルグリッド**：`3×4`・`3×6`・`3×5` ボックスラベル・`2×4` の論文向けプリセット、自由な行列数、カラー回転チャンネルラベル、自動アスペクトフィル、パネル記号（`A`/`B`/`C`）、スケールバー設定に対応。
- **フローサイトメトリー図版**：太黒 L 字矢印と論文向け細矢印、行ごとの X/Y 軸ラベル、Gating 見出し＋下線、右側 `% of Parent` 縦ラベル、軸を切らない収容表示、右クリック編集の UL/UR/LL/LR 象限パーセントに対応。
- **個別編集可能な Office 出力**：外部ライブラリ不要の純 Python OOXML 生成エンジン（`python-pptx` 不要）を内蔵。画像・テキスト・回転ラベル・スケールバー・Gating 線・L 字矢印がすべて独立した PowerPoint オブジェクトとして出力され、Word 表コピーや 300+ DPI PNG / SVG 保存もワンクリックです。
- **高速ネイティブ＆完全オフライン**：純 PyQt6 で瞬時に起動し、**100% ローカル・オフライン動作**（実験画像が外部へ送信されることはありません）。設定は `~/.biofigure_studio_memory.json` に自動保存（`.bfproj` 共有対応）され、左上 `🌐` から 5 言語を即時切替できます。

---

## 4ステップワークフロー

```text
① テンプレート / グリッド  →  ② 画像をドラッグ配置  →  ③ 余白とラベル調整  →  ④ Office 形式で出力
```

1. **テンプレート / グリッド選択**：定番プリセットを選ぶか、HiDPI 対応ステッパーで行数・列数を指定します。
2. **画像をドラッグ配置**：Finder / エクスプローラーから単一または複数画像をキャンバスへドラッグ（複数選択で左上から順に配置）、または「一括画像選択」を使用します。
3. **余白とラベル調整**：セル幅・高さ、間隔、自動中央揃えの群見出し、チャンネル色、スケールバー、象限パーセントを微調整します。
4. **Office 形式で出力**：個別編集可能な `.pptx` 出力、Word/PPT へのコピー、または高解像度 PNG / SVG 保存を行います。

---

## ダウンロード

[**GitHub Releases**](https://github.com/AlanChang-2002/BioFigure_Studio/releases) からビルド済みアプリをそのままダウンロードできます（**Python 不要**）：

| プラットフォーム | ファイル名 | 起動方法 |
| :--- | :--- | :--- |
| **Windows** *(単一ファイル版)* | `BioFigure-Studio-Windows-x64.exe` | ダブルクリックでそのまま起動 |
| **Windows** *(高速起動ポータブル版)* | `BioFigure-Studio-Windows-x64-portable.zip` | 展開して `BioFigure Studio.exe` を起動（即時起動） |
| **macOS** *(Apple Silicon)* | `BioFigure-Studio-macOS-arm64.zip` | 展開して `BioFigure Studio.app` を起動 |
| **Linux** *(ポータブル AppImage)* | `BioFigure-Studio-Linux-x86_64.AppImage` | 実行権限を付与（`chmod +x`）して起動 |
| **Linux** *(Ubuntu / Debian)* | `BioFigure-Studio-Linux-amd64.deb` | `sudo apt install ./BioFigure-Studio-Linux-amd64.deb` |

<details>
<summary><strong>初回起動時に「開発元を検証できません」や「Windows によって PC が保護されました」と表示された場合</strong></summary>

本ソフトはオープンソースであり、**完全にローカル・オフラインで動作**します（画像やデータが外部に送信されることはありません）。有料の Apple / Microsoft 商用証明書で署名されていないため、初回起動時のみセキュリティ警告が表示されることがあります：

- **macOS**：**完了（Done）** をクリック → **システム設定 → プライバシーとセキュリティ** を開き、下部の **このまま開く（Open Anyway）** をクリック（またはターミナルで `xattr -rd com.apple.quarantine "/Applications/BioFigure Studio.app"` を実行）。
- **Windows**：**詳細情報（More info）** → **実行（Run anyway）** をクリック。

</details>

---

## ソースコードから実行

**Python 3.10 以上**と `PyQt6`（実行時依存ライブラリはこれのみ）が必要です。

### Windows（ZIP をダウンロードしてワンクリック起動）

1. **Python 3.10 以上**をインストールします（**「Add python.exe to PATH」** をオン）。
2. GitHub で **`Code` → `Download ZIP`** をクリックしてダウンロードし、**ZIP を展開**します。
3. 展開したフォルダ内の **`run_win.bat`** をダブルクリックします（初回のみ `PyQt6` を自動インストールし、コンソール非表示で起動します）。

### macOS / Linux / Windows（ターミナル）

```bash
git clone https://github.com/AlanChang-2002/BioFigure_Studio.git
cd BioFigure_Studio

pip install -r requirements.txt
python main.py
```

ローカルパッケージとしてインストールして起動することもできます：

```bash
pip install -e .
biofigure-studio
```

---

## プロジェクト構成とコントリビューション

<details>
<summary><strong>ディレクトリ構成を表示</strong></summary>

```text
BioFigure_Studio/
├── main.py                        # ネイティブ PyQt6 エントリーポイント
├── make_icons.py                  # HiDPI アプリアイコン生成スクリプト (PNG/ICO/ICNS)
├── biofigure_studio/
│   ├── __init__.py                # バージョン情報
│   ├── i18n.py                    # 多言語モジュール (EN / 繁中 / 简中 / 日本語 / 한국어)
│   ├── models.py                  # プリセット・状態正規化・JSON 自動保存ストア
│   ├── renderer.py                # 共通レイアウト計算・QPainter 描画エンジン
│   ├── canvas_widget.py           # ドラッグ＆ドロップ対応キャンバス・象限編集ダイアログ
│   ├── pptx_exporter.py           # 純 Python ゼロ依存 OOXML (.pptx) エクスポーター
│   └── main_window.py             # 3 ペイン 4 ステップ UI メインウィンドウ
├── docs/screenshots/              # プレビュー用スクリーンショット
├── run_win.bat                    # Windows ワンクリック起動スクリプト（ZIP 展開後すぐ実行可能）
├── requirements.txt               # 実行時依存ライブラリ (PyQt6)
├── pyproject.toml                 # Python パッケージ設定
├── README*.md                     # 多言語ドキュメント (EN / 繁中 / 简中 / JA / KO)
├── CONTRIBUTING.md                # コントリビューション・翻訳追加ガイド
├── CHANGELOG.md                   # 変更履歴
└── LICENSE                        # GNU GPL-3.0 ライセンス
```

</details>

- **コントリビューション・翻訳追加**：Issue・PR・新しい言語翻訳を歓迎します。言語追加は [`biofigure_studio/i18n.py`](biofigure_studio/i18n.py) のみで完結します（詳しくは [`CONTRIBUTING.md`](CONTRIBUTING.md)）。
- **メンテナー**：[AlanChang-2002](https://github.com/AlanChang-2002)
- **ライセンス**：[GNU General Public License v3.0 (GPL-3.0)](LICENSE)（PyQt6 と完全互換）。

---

*本プロジェクトは AI の支援を受けて開発されました（Developed with AI assistance）。*
