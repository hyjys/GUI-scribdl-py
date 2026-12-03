# GUI Scribdl-py

한국어 | [English](#english)

[`coflyn/scribdl-py`](https://github.com/coflyn/scribdl-py)를 바탕으로 만든 Windows 데스크톱 GUI입니다. CustomTkinter에서 Scribd 링크를 입력하고 페이지 범위, 렌더링 배율, 저장 폴더를 지정해 PDF로 저장합니다. 스캔 페이지는 선택적으로 한국어 OCR을 적용해 검색 가능한 PDF로 만듭니다.

## 기능

- Scribd 링크 한 개 또는 TXT 목록 처리
- 페이지 전체 또는 특정 페이지 범위 저장
- 표준(1×) 및 고해상도(2×) 렌더링
- 저장 폴더 선택, 페이지 진행 상황과 작업 로그 표시
- 선택 OCR: PaddleOCR의 `korean_PP-OCRv5_mobile_rec`로 한글·영문 인식
- Noto Sans CJK KR 글꼴을 포함한 PDF 텍스트 레이어 생성

## 사용 범위 및 법적 고지

이 프로그램은 사용자가 소유하거나, 저장할 명시적 권한을 받았거나, 관련 법률과 Scribd 이용 약관에 따라 개인적으로 보관할 수 있는 자료에만 사용해야 합니다. 창작자의 저작권과 Scribd의 이용 약관을 확인하고 준수하세요. 저장한 PDF를 허가 없이 공유·판매·게시하거나 다른 사람에게 배포하지 마세요.

이 프로그램은 로그인, 쿠키 가져오기, 유료 구독 제한·접근 제어·DRM 우회를 제공하지 않습니다. 문서가 로그인이나 권한을 요구하거나 페이지가 표시되지 않으면 작업을 중단하고 접근 제한을 우회하려 하지 마세요. 자료에 대한 권리와 사용 범위를 확인할 책임은 사용자에게 있습니다. 이 소프트웨어는 법률 자문이나 특정 사용 목적에 대한 권리 보증을 제공하지 않습니다.

## 실행

Windows 10/11과 Python 3.10 이상이 필요합니다.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-gui.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe gui_app.py
```

링크를 한 줄에 하나씩 입력하거나 TXT 목록을 불러옵니다. 페이지 범위는 `all`, `1-10`, `1,3,5` 형식으로 입력합니다. 중단 요청은 현재 페이지 처리가 끝난 뒤 적용됩니다.

## 한국어 OCR

OCR은 별도 PaddlePaddle CPU 런타임을 사용합니다. PaddleOCR/PaddlePaddle 호환성을 고려해 Python 3.13을 사용합니다.

```powershell
py -3.13 -m venv .venv-ocr
.\.venv-ocr\Scripts\python.exe -m pip install -r requirements-ocr.txt
.\.venv-ocr\Scripts\python.exe -m playwright install chromium
.\.venv-ocr\Scripts\python.exe gui_app.py
```

GUI에서 **스캔 페이지 한국어 OCR**을 선택하면 각 페이지를 백그라운드 스레드에서 인식하며 OCR 진행률을 표시합니다. OCR 완료 후 원본 페이지 이미지는 유지하고, 인식한 텍스트를 보이지 않는 검색 레이어로 PDF에 삽입합니다. Noto Sans CJK KR 글꼴은 PDF 안에 포함됩니다. PaddleOCR 모델은 첫 OCR 실행 때 내려받습니다. Windows 사용자 경로에 한글 등 ASCII 외 문자가 있으면 모델 캐시는 ASCII 경로에 저장합니다(기본 공용 문서 폴더, 쓰기 불가 시 Windows 임시 폴더).

## Windows 실행 파일 빌드

기본 빌드:

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

OCR 런타임을 포함하는 빌드:

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1 -IncludeOCR
```

OCR 포함 빌드는 별도의 Python 3.13 환경을 사용하고 용량이 커집니다. PaddleOCR 모델은 실행 후 첫 OCR 요청에서 다운로드됩니다. Chromium을 포함하지 않는 작은 빌드는 `-WithoutChromium`을 함께 지정하며, 실행 PC에 Chromium, Chrome 또는 Edge가 있어야 합니다.

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1 -IncludeOCR -WithoutChromium
```

실행 파일은 `dist\GUI-Scribdl-py\GUI-Scribdl-py.exe`에 생성됩니다. 빌드 폴더 전체를 함께 배포하세요.

Inno Setup 7이 설치되어 있으면 `-BuildInstaller`를 추가해 설치 파일도 만들 수 있습니다. 설치 파일은 비일체형(onedir) 빌드 폴더 전체를 포함하고, `lzma2/ultra64` 최대 압축을 사용합니다.

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1 -BuildInstaller
powershell -ExecutionPolicy Bypass -File .\build.ps1 -IncludeOCR -BuildInstaller
```

설치 파일은 `dist\GUI-Scribdl-py-0.1.2-windows-x64-setup.exe` 또는 OCR 버전의 `dist\GUI-Scribdl-py-ocr-0.1.2-windows-x64-setup.exe`로 생성됩니다.

GitHub Actions의 `Windows build` 워크플로는 `windows-latest`에서 Python 3.13.17로 기본 빌드와 OCR 포함 빌드를 각각 만들고, 각 onedir 폴더와 최대 압축 Inno Setup 설치 파일 및 SHA-256 파일을 workflow artifact로 업로드합니다.

## 라이선스 및 출처

GUI Scribdl-py는 **GNU AGPL-3.0-or-later**로 배포합니다. 전체 라이선스는 `LICENSE`에 있습니다.

- 다운로드 엔진은 [coflyn/scribdl-py](https://github.com/coflyn/scribdl-py)에서 가져왔으며 원본 MIT 고지를 `THIRD_PARTY_LICENSES/scribdl-py-MIT.txt`에 보존합니다.
- PDF OCR 텍스트 레이어는 AGPLv3인 PyMuPDF를 사용하며 고지문은 `THIRD_PARTY_LICENSES/PyMuPDF-COPYING.txt`에 있습니다.
- PaddleOCR/PaddlePaddle은 Apache License 2.0을 따릅니다. 고지문은 `THIRD_PARTY_LICENSES/Apache-2.0.txt`에 있습니다.
- 동봉한 Noto Sans CJK KR 글꼴은 SIL Open Font License 1.1에 따라 배포합니다. 고지문은 `THIRD_PARTY_LICENSES/NotoSansCJK-OFL.txt`에 있습니다.

---

<a id="english"></a>

## English

A Windows desktop GUI based on [`coflyn/scribdl-py`](https://github.com/coflyn/scribdl-py). Enter Scribd links in the CustomTkinter interface, choose a page range, render scale, and output folder, then save as PDF. Scanned pages can optionally be OCR-processed into searchable PDFs.

### Features

- Process one Scribd link or a TXT list
- Save all pages or a selected page range
- Standard (1×) and high-resolution (2×) rendering
- Choose an output folder and view page progress and task logs
- Optional Korean OCR with PaddleOCR's `korean_PP-OCRv5_mobile_rec`
- Add a searchable text layer with bundled Noto Sans CJK KR

### Intended Use and Legal Disclaimer

Use this program only for documents that you own, have explicit permission to save, or may personally archive under applicable law and Scribd's Terms of Service. Respect creators' copyrights and Scribd's terms. Do not share, sell, publish, or redistribute saved PDFs without authorization.

This program does not provide sign-in, cookie import, or a way to bypass subscription limits, access controls, or DRM. If a document requires sign-in or permission, or its pages are unavailable, stop and do not try to bypass those restrictions. You are responsible for confirming your rights to each document and your intended use. This software does not provide legal advice or guarantee that a particular use is permitted.

### Run from source

Windows 10/11 and Python 3.10 or later are required.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-gui.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe gui_app.py
```

Enter one link per line or load a TXT list. Page selections accept `all`, `1-10`, or `1,3,5`. A stop request takes effect after the current page.

### Korean OCR

OCR uses the separate PaddlePaddle CPU runtime. Python 3.13 is used for compatibility with PaddleOCR and PaddlePaddle.

```powershell
py -3.12 -m venv .venv-ocr
.\.venv-ocr\Scripts\python.exe -m pip install -r requirements-ocr.txt
.\.venv-ocr\Scripts\python.exe -m playwright install chromium
.\.venv-ocr\Scripts\python.exe gui_app.py
```

Select **Korean OCR for scanned pages** to run recognition on a background worker and view page-level OCR progress. The original page images are retained and recognized text is added as an invisible searchable layer. Noto Sans CJK KR is embedded in the PDF. PaddleOCR downloads its model the first time OCR is used. If the Windows user path contains non-ASCII characters, models use an ASCII-only cache path (Public Documents by default, with Windows Temp as a fallback).

### Build for Windows

Standard build:

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

Build with the OCR runtime:

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1 -IncludeOCR
```

The OCR build uses a separate Python 3.13 environment and is larger. PaddleOCR downloads its model the first time OCR is requested. For a smaller build without Chromium, add `-WithoutChromium`; the target PC must have Chromium, Chrome, or Edge installed.

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1 -IncludeOCR -WithoutChromium
```

The executable is created at `dist\GUI-Scribdl-py\GUI-Scribdl-py.exe`. Distribute the complete build folder.

If Inno Setup 7 is installed, add `-BuildInstaller` to create an installer. It packages the complete onedir build and uses maximum `lzma2/ultra64` compression.

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1 -BuildInstaller
powershell -ExecutionPolicy Bypass -File .\build.ps1 -IncludeOCR -BuildInstaller
```

The installers are written to `dist\GUI-Scribdl-py-0.1.2-windows-x64-setup.exe` and `dist\GUI-Scribdl-py-ocr-0.1.2-windows-x64-setup.exe`.

The `Windows build` GitHub Actions workflow creates two artifacts on `windows-latest`: the standard GUI and the OCR-enabled GUI, both with Python 3.13.17. Each artifact includes its onedir folder, maximum-compression Inno Setup installer, and SHA-256 file.

### License and attribution

GUI Scribdl-py is distributed under the **GNU AGPL-3.0-or-later**. See `LICENSE` for the full license text.

- The download engine is based on [coflyn/scribdl-py](https://github.com/coflyn/scribdl-py); its original MIT notice is preserved in `THIRD_PARTY_LICENSES/scribdl-py-MIT.txt`.
- The searchable PDF layer uses PyMuPDF, which is licensed under AGPLv3. Its license is in `THIRD_PARTY_LICENSES/PyMuPDF-COPYING.txt`.
- PaddleOCR/PaddlePaddle are licensed under Apache License 2.0. The license is in `THIRD_PARTY_LICENSES/Apache-2.0.txt`.
- The bundled Noto Sans CJK KR font is licensed under SIL Open Font License 1.1. The license is in `THIRD_PARTY_LICENSES/NotoSansCJK-OFL.txt`.
