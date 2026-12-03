# SPDX-License-Identifier: AGPL-3.0-or-later

param(
    [switch]$WithoutChromium,
    [switch]$IncludeOCR,
    [string]$PythonExecutable
)

$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
$venvDirectory = if ($IncludeOCR) { '.venv-ocr' } else { '.venv' }
$pythonSelector = if ($IncludeOCR) { '-3.13' } else { '-3' }
$requirementsFile = if ($IncludeOCR) { 'requirements-ocr.txt' } else { 'requirements-build.txt' }
$venvPython = Join-Path $projectRoot ($venvDirectory + '\Scripts\python.exe')

Push-Location -LiteralPath $projectRoot
try {
    if (-not (Test-Path -LiteralPath $venvPython)) {
        if ($PythonExecutable) {
            if (-not (Test-Path -LiteralPath $PythonExecutable)) {
                throw ('Python 실행 파일을 찾을 수 없습니다: ' + $PythonExecutable)
            }
            & $PythonExecutable -m venv (Join-Path $projectRoot $venvDirectory)
        }
        else {
            & py $pythonSelector -m venv (Join-Path $projectRoot $venvDirectory)
        }
        if ($LASTEXITCODE -ne 0) { throw 'Python 가상환경을 만들지 못했습니다.' }
    }

    & $venvPython -m pip install -r (Join-Path $projectRoot $requirementsFile)
    if ($LASTEXITCODE -ne 0) { throw 'Python 의존성 설치에 실패했습니다.' }

    $pyinstallerArgs = @(
        '--noconfirm', '--clean', '--onedir', '--windowed',
        '--name', 'GUI-Scribdl-py',
        '--collect-all', 'customtkinter',
        '--collect-all', 'playwright',
        '--collect-all', 'img2pdf',
        '--collect-all', 'PIL',
        '--collect-all', 'click',
        '--collect-all', 'pikepdf',
        '--copy-metadata', 'playwright',
        '--add-data', ((Join-Path $projectRoot 'config.ini') + ';.'),
        '--add-data', ((Join-Path $projectRoot 'LICENSE') + ';.'),
        '--add-data', ((Join-Path $projectRoot 'README.md') + ';.'),
        '--add-data', ((Join-Path $projectRoot 'THIRD_PARTY_LICENSES') + ';THIRD_PARTY_LICENSES'),
        '--distpath', (Join-Path $projectRoot 'dist'),
        '--workpath', (Join-Path $projectRoot 'build'),
        '--specpath', (Join-Path $projectRoot 'build')
    )

    if ($IncludeOCR) {
        $paddleCollect = @(
            '--collect-all', 'paddle',
            '--collect-all', 'paddleocr',
            '--collect-all', 'paddlex',
            '--collect-all', 'pymupdf',
            '--collect-all', 'cv2',
            '--copy-metadata', 'paddleocr',
            '--copy-metadata', 'paddlepaddle',
            '--copy-metadata', 'pymupdf',
            '--add-data', ((Join-Path $projectRoot 'assets\fonts\NotoSansCJKkr-Regular.ttf') + ';assets/fonts')
        )
        $pyinstallerArgs += $paddleCollect
    }

    if (-not $WithoutChromium) {
        & $venvPython -m playwright install chromium
        if ($LASTEXITCODE -ne 0) { throw 'Playwright Chromium 설치에 실패했습니다.' }
        $browserRoot = Join-Path $env:LOCALAPPDATA 'ms-playwright'
        if (-not (Test-Path -LiteralPath $browserRoot)) {
            throw 'Playwright 브라우저 폴더를 찾을 수 없습니다.'
        }
        $pyinstallerArgs += @('--add-data', ($browserRoot + ';ms-playwright'))
    }

    $pyinstallerArgs += (Join-Path $projectRoot 'gui_app.py')
    & $venvPython -m PyInstaller @pyinstallerArgs
    if ($LASTEXITCODE -ne 0) { throw 'GUI Scribdl-py 빌드에 실패했습니다.' }

    Write-Output ('빌드 완료: ' + (Join-Path $projectRoot 'dist\GUI-Scribdl-py\GUI-Scribdl-py.exe'))
    if ($IncludeOCR) {
        Write-Output 'OCR 포함 빌드입니다. PaddleOCR 한국어 모델은 첫 OCR 실행 때 내려받습니다.'
    }
    if ($WithoutChromium) {
        Write-Output '이 빌드는 실행 PC에 Chromium, Chrome 또는 Edge가 설치되어 있어야 합니다.'
    }
}
finally {
    Pop-Location
}
