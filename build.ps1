# SPDX-License-Identifier: AGPL-3.0-or-later

param(
    [switch]$WithoutChromium,
    [switch]$IncludeOCR,
    [string]$PythonExecutable,
    [switch]$BuildInstaller,
    [string]$InnoCompiler = ''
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
            '--copy-metadata', 'paddlex',
            '--add-data', ((Join-Path $projectRoot 'assets\fonts\NotoSansCJKkr-Regular.ttf') + ';assets/fonts')
        )
        $paddleOcrExtras = @(
            @{ Distribution = 'beautifulsoup4'; Module = 'bs4' },
            @{ Distribution = 'einops'; Module = 'einops' },
            @{ Distribution = 'ftfy'; Module = 'ftfy' },
            @{ Distribution = 'imagesize'; Module = 'imagesize' },
            @{ Distribution = 'Jinja2'; Module = 'jinja2' },
            @{ Distribution = 'latex2mathml'; Module = 'latex2mathml' },
            @{ Distribution = 'lxml'; Module = 'lxml' },
            @{ Distribution = 'opencv-contrib-python'; Module = 'cv2' },
            @{ Distribution = 'openpyxl'; Module = 'openpyxl' },
            @{ Distribution = 'premailer'; Module = 'premailer' },
            @{ Distribution = 'pyclipper'; Module = 'pyclipper' },
            @{ Distribution = 'pypdfium2'; Module = 'pypdfium2' },
            @{ Distribution = 'python-bidi'; Module = 'bidi' },
            @{ Distribution = 'regex'; Module = 'regex' },
            @{ Distribution = 'safetensors'; Module = 'safetensors' },
            @{ Distribution = 'scikit-learn'; Module = 'sklearn' },
            @{ Distribution = 'scipy'; Module = 'scipy' },
            @{ Distribution = 'sentencepiece'; Module = 'sentencepiece' },
            @{ Distribution = 'shapely'; Module = 'shapely' },
            @{ Distribution = 'tiktoken'; Module = 'tiktoken' },
            @{ Distribution = 'tokenizers'; Module = 'tokenizers' }
        )
        foreach ($dependency in $paddleOcrExtras) {
            $paddleCollect += @(
                '--collect-all', $dependency.Module,
                '--copy-metadata', $dependency.Distribution
            )
        }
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

    $appDirectory = Join-Path $projectRoot 'dist\GUI-Scribdl-py'
    Copy-Item -LiteralPath (Join-Path $projectRoot 'LICENSE') -Destination $appDirectory -Force
    Copy-Item -LiteralPath (Join-Path $projectRoot 'README.md') -Destination $appDirectory -Force
    Copy-Item -LiteralPath (Join-Path $projectRoot 'THIRD_PARTY_LICENSES') -Destination $appDirectory -Recurse -Force

    Write-Output ('빌드 완료: ' + (Join-Path $appDirectory 'GUI-Scribdl-py.exe'))
    if ($IncludeOCR) {
        Write-Output 'OCR 포함 빌드입니다. PaddleOCR 한국어 모델은 첫 OCR 실행 때 내려받습니다.'
    }
    if ($WithoutChromium) {
        Write-Output '이 빌드는 실행 PC에 Chromium, Chrome 또는 Edge가 설치되어 있어야 합니다.'
    }

    if ($BuildInstaller) {
        $innoCompilerPath = $InnoCompiler
        if (-not $innoCompilerPath) {
            $innoCandidates = @()
            if ($env:ProgramFiles) {
                $innoCandidates += Join-Path $env:ProgramFiles 'Inno Setup 7\ISCC.exe'
            }
            $programFilesX86 = [Environment]::GetEnvironmentVariable('ProgramFiles(x86)')
            if ($programFilesX86) {
                $innoCandidates += Join-Path $programFilesX86 'Inno Setup 7\ISCC.exe'
            }
            if ($env:LOCALAPPDATA) {
                $innoCandidates += Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 7\ISCC.exe'
            }
            $innoCompilerPath = $innoCandidates |
                Where-Object { Test-Path -LiteralPath $_ } |
                Select-Object -First 1
            if (-not $innoCompilerPath) {
                $isccCommand = Get-Command 'ISCC.exe' -ErrorAction SilentlyContinue
                if ($isccCommand -and $isccCommand.Source -match '(?i)Inno Setup 7') {
                    $innoCompilerPath = $isccCommand.Source
                }
            }
        }
        if (-not $innoCompilerPath -or -not (Test-Path -LiteralPath $innoCompilerPath)) {
            throw 'Inno Setup 7 이상을 설치하거나 -InnoCompiler 경로를 지정해 주세요.'
        }

        $appVersionSource = Get-Content -LiteralPath (Join-Path $projectRoot 'gui_app.py') -Raw
        if ($appVersionSource -notmatch 'APP_VERSION\s*=\s*"([0-9]+(?:\.[0-9]+){1,3})"') {
            throw '앱 버전 정보를 읽을 수 없습니다.'
        }
        $appVersion = $Matches[1]
        $stageDirectory = Join-Path $projectRoot 'dist\GUI-Scribdl-py'
        $releaseDirectory = Join-Path $projectRoot 'dist'
        $installerSuffix = if ($IncludeOCR) { '-ocr' } else { '' }
        $innoArguments = @(
            ('/DAppVersion=' + $appVersion),
            ('/DStageDir=' + $stageDirectory),
            ('/DReleaseDir=' + $releaseDirectory),
            (Join-Path $projectRoot 'installer\gui-scribdl-py.iss')
        )
        if ($installerSuffix) {
            $innoArguments = @(
                ('/DAppVersion=' + $appVersion),
                ('/DStageDir=' + $stageDirectory),
                ('/DReleaseDir=' + $releaseDirectory),
                ('/DInstallerSuffix=' + $installerSuffix),
                (Join-Path $projectRoot 'installer\gui-scribdl-py.iss')
            )
        }
        & $innoCompilerPath @innoArguments
        if ($LASTEXITCODE -ne 0) { throw 'Inno 설치 파일 생성에 실패했습니다.' }

        $installerLabel = if ($IncludeOCR) { 'GUI-Scribdl-py-ocr-' } else { 'GUI-Scribdl-py-' }
        $installerOutput = Join-Path $releaseDirectory ($installerLabel + $appVersion + '-windows-x64-setup.exe')
        if (-not (Test-Path -LiteralPath $installerOutput)) {
            throw ('Inno 설치 파일을 찾을 수 없습니다: ' + $installerOutput)
        }
        $installerHash = (Get-FileHash -LiteralPath $installerOutput -Algorithm SHA256).Hash.ToLowerInvariant()
        ($installerHash + '  ' + (Split-Path -Leaf $installerOutput)) |
            Set-Content -LiteralPath ($installerOutput + '.sha256') -Encoding ascii
        Write-Output ('설치 파일 빌드 완료: ' + $installerOutput)
    }
}
finally {
    Pop-Location
}
