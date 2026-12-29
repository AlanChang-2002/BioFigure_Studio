<p align="center">
  <img src="icon.png" alt="BioFigure Studio 아이콘" width="108" />
</p>

<h1 align="center">BioFigure Studio</h1>

<p align="center">
  <strong>형광 현미경 그리드와 유세포 분석 피규어를 깔끔하게 정렬——이미지를 하나하나 수동으로 맞출 필요가 없습니다.</strong>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="#다운로드"><strong>다운로드</strong></a> ·
  <a href="#4단계-워크플로">4단계 워크플로</a> ·
  <a href="#소스에서-실행">소스에서 실행</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/GUI-PyQt6-41CD52?logo=qt&logoColor=white" alt="PyQt6" />
  <img src="https://img.shields.io/badge/Platform-macOS%20%7C%20Windows%20%7C%20Linux-64748B" alt="Platforms" />
  <img src="https://img.shields.io/badge/License-GPL--3.0-15803D" alt="GPL-3.0 License" />
</p>

---

**BioFigure Studio**는 생명과학·의생명 연구자를 위한 가벼운 네이티브 데스크톱 레이아웃 도구입니다. 이미지를 드래그해 간격과 라벨만 맞추면 **개별 편집 가능한 PowerPoint (`.pptx`)**, Word 표, 300+ DPI PNG, 벡터 SVG로 100% 오프라인에서 바로 내보낼 수 있습니다.

## 스크린샷

### 형광 현미경 다중 채널 그리드
![형광 이미지 그리드 모드](docs/screenshots/fluorescence_ko.png)

### 유세포 분석 레이아웃 (L자 축 화살표 및 사분면 백분율)
![유세포 분석 모드](docs/screenshots/flow_ko.png)

---

## 주요 특징

- **형광 현미경 그리드**: 논문용 프리셋(`3×4`, `3×6`, `3×5` 박스 라벨, `2×4`), 사용자 지정 행/열, 컬러 회전 채널 라벨, 자동 비율 채우기 크롭, 패널 문자(`A`/`B`/`C`), 스케일 바 지원.
- **유세포 분석(Flow Cytometry) 패널**: 굵은 검정 및 저널 스타일 얇은 L 화살표, 행별 X/Y 축 라벨, Gating 제목 및 밑줄, 오른쪽 `% of Parent` 세로 라벨, 축 잘림 방지 맞춤(contain), 우클릭 UL/UR/LL/LR 사분면 백분율 오버레이 지원.
- **완벽한 편집 가능 Office 내보내기**: 외부 라이브러리 없는 순수 Python OOXML 생성기(`python-pptx` 불필요)로 모든 이미지·텍스트·회전 라벨·스케일 바·Gating 선·L 화살표가 개별 편집 가능한 PowerPoint 객체로 저장됩니다. Word 표 복사 및 300+ DPI PNG / 벡터 SVG 내보내기도 지원합니다.
- **즉시 실행 & 오프라인 프라이버시**: 순수 PyQt6 네이티브 앱으로 **100% 로컬 오프라인 실행**(실험 이미지가 외부로 업로드되지 않음). 프로젝트는 `~/.biofigure_studio_memory.json`에 자동 저장(`.bfproj` 백업/공유 지원)되며 좌상단 `🌐` 버튼으로 5개 언어를 즉시 전환할 수 있습니다.

---

## 4단계 워크플로

```text
① 레이아웃 / 그리드 선택  →  ② 슬롯에 이미지 드래그  →  ③ 간격 및 라벨 조정  →  ④ 편집 가능한 Office 출력
```

1. **레이아웃 / 그리드 선택**: 논문용 프리셋을 선택하거나 HiDPI 안전 스테퍼로 행·열 개수를 지정합니다.
2. **슬롯에 이미지 드래그**: Finder / 파일 탐색기에서 단일 또는 여러 이미지를 캔버스로 드래그(다중 선택 시 좌→우, 상→하 순서대로 배치)하거나 **이미지 일괄 추가**를 사용합니다.
3. **간격 및 라벨 조정**: 셀 크기, 간격, 자동 중앙 정렬 그룹 제목, 채널 색상, 스케일 바, 사분면 백분율을 미세 조정합니다.
4. **편집 가능한 Office 출력**: 개별 편집 가능한 `.pptx` 내보내기, Word/PPT 클립보드 복사, 또는 고해상도 PNG / 벡터 SVG 저장을 실행합니다.

---

## 다운로드

[**GitHub Releases**](https://github.com/AlanChang-2002/BioFigure_Studio/releases)에서 빌드된 실행 파일을 바로 다운로드하세요(**Python 설치 불필요**):

| 플랫폼 | 파일명 | 실행 방법 |
| :--- | :--- | :--- |
| **Windows** *(단일 파일)* | `BioFigure-Studio-Windows-x64.exe` | 다운로드 후 더블클릭으로 실행 |
| **Windows** *(빠른 실행 휴대용)* | `BioFigure-Studio-Windows-x64-portable.zip` | 압축 해제 후 `BioFigure Studio.exe` 실행 (즉시 실행) |
| **macOS** *(Apple Silicon)* | `BioFigure-Studio-macOS-arm64.zip` | 압축 해제 후 `BioFigure Studio.app` 실행 |
| **Linux** *(휴대용 AppImage)* | `BioFigure-Studio-Linux-x86_64.AppImage` | 실행 권한 부여(`chmod +x`) 후 실행 |
| **Linux** *(Ubuntu / Debian)* | `BioFigure-Studio-Linux-amd64.deb` | `sudo apt install ./BioFigure-Studio-Linux-amd64.deb` |

<details>
<summary><strong>최초 실행 시 '개발자를 확인할 수 없음' 또는 'Windows의 PC 보호' 경고가 뜨나요? (해결 방법)</strong></summary>

BioFigure Studio는 오픈소스이며 **100% 로컬 오프라인으로 동작**합니다(이미지나 데이터가 외부로 전송되지 않습니다). 유료 Apple / Microsoft 상용 코드 서명이 없기 때문에 최초 실행 시 한 번 보안 안내가 표시될 수 있습니다:

- **macOS**: **완료(Done)** 클릭 → **시스템 설정 → 개인정보 보호 및 보안** 하단의 **확인 없이 열기(Open Anyway)** 클릭(또는 터미널에서 `xattr -rd com.apple.quarantine "/Applications/BioFigure Studio.app"` 실행).
- **Windows**: **추가 정보(More info)** → **실행(Run anyway)** 클릭.

</details>

---

## 소스에서 실행

**Python 3.10 이상**과 `PyQt6`(유일한 런타임 의존 패키지)가 필요합니다.

### Windows (ZIP 다운로드 → 원클릭 실행)

1. **Python 3.10 이상**을 설치합니다(설치 시 **"Add python.exe to PATH"** 체크).
2. GitHub에서 **`Code` → `Download ZIP`**으로 다운로드한 뒤 **압축을 완전히 해제**합니다.
3. 폴더 안의 **`run_win.bat`**을 더블클릭합니다(최초 실행 시 `PyQt6`를 자동 설치하고 콘솔 창 없이 실행합니다).

### macOS / Linux / Windows (터미널)

```bash
git clone https://github.com/AlanChang-2002/BioFigure_Studio.git
cd BioFigure_Studio

pip install -r requirements.txt
python main.py
```

로컬 패키지로 설치하여 어디서나 실행할 수도 있습니다:

```bash
pip install -e .
biofigure-studio
```

---

## 프로젝트 구조 및 기여

<details>
<summary><strong>프로젝트 디렉터리 구조 보기</strong></summary>

```text
BioFigure_Studio/
├── main.py                        # 네이티브 PyQt6 진입점
├── make_icons.py                  # HiDPI 앱 아이콘 생성기 (PNG/ICO/ICNS)
├── biofigure_studio/
│   ├── __init__.py                # 패키지 버전 메타데이터
│   ├── i18n.py                    # 다국어 엔진 (EN / 繁中 / 简中 / 日本語 / 한국어)
│   ├── models.py                  # 프리셋, 상태 정규화 및 영구 JSON 저장소
│   ├── renderer.py                # 통합 레이아웃 계산 및 QPainter 렌더링 엔진
│   ├── canvas_widget.py           # 대화형 드래그 앤 드롭 캔버스 및 사분면 편집기
│   ├── pptx_exporter.py           # 순수 Python 무의존 OOXML (.pptx) 내보내기 엔진
│   └── main_window.py             # 3패널 미니멀 4단계 스튜디오 UI
├── docs/screenshots/              # 앱 미리보기 스크린샷
├── run_win.bat                    # Windows 원클릭 실행 스크립트 (ZIP 압축 해제 후 바로 실행)
├── requirements.txt               # 런타임 의존성 (PyQt6)
├── pyproject.toml                 # Python 패키징 메타데이터
├── README*.md                     # 다국어 문서 (EN / 繁中 / 简中 / JA / KO)
├── CONTRIBUTING.md                # 기여 및 번역 추가 가이드
├── CHANGELOG.md                   # 변경 이력
└── LICENSE                        # GNU GPL-3.0 라이선스
```

</details>

- **기여 및 번역 추가**: 버그 리포트, PR, 새 언어 번역을 환영합니다. 언어 추가는 [`biofigure_studio/i18n.py`](biofigure_studio/i18n.py) 파일 하나로 가능합니다(자세한 내용은 [`CONTRIBUTING.md`](CONTRIBUTING.md)).
- **유지관리**: [AlanChang-2002](https://github.com/AlanChang-2002)
- **라이선스**: PyQt6와 완전히 호환되는 [GNU General Public License v3.0 (GPL-3.0)](LICENSE).

---

*이 프로젝트는 AI의 도움을 받아 개발되었습니다 (Developed with AI assistance).*
