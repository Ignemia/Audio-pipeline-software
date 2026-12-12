<#
.SYNOPSIS
    One-shot ResonantAudio setup for Windows: Python, .venv, dependencies and the Silero VAD model.

.DESCRIPTION
    Safe to run again at any time (for example after every git pull). Steps:
      1. Find Python 3.12-3.14 (py launcher, then PATH); install Python 3.13 with winget if none.
      2. Create .venv, or rebuild it when it is broken or on an unsupported Python version.
      3. Install requirements.txt (deepfilternet is skipped: unused and has no 3.12+ wheel, KD-012).
      4. Download silero_vad.onnx into assets/models/ unless a verified copy is already there.
      5. Check that onnxruntime opens the model, so the speech gate runs Silero instead of the
         loudness heuristic.

.EXAMPLE
    .\setup.ps1            # runtime setup
    .\setup.ps1 --dev      # also install test/lint tools (requirements-dev.txt)
    .\setup.ps1 --rebuild  # delete and recreate .venv

    If scripts are blocked: powershell -ExecutionPolicy Bypass -File .\setup.ps1
#>

$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
$VenvDir = Join-Path $Root '.venv'
$VenvPython = Join-Path $VenvDir 'Scripts\python.exe'
$StateDir = Join-Path $Root '.run'
$SupportedMinors = @(13, 14, 12)   # preference order; all are CI-gated
$WingetPythonId = 'Python.Python.3.13'

$WantDev = $args -contains '--dev'
$WantRebuild = $args -contains '--rebuild'

function Write-Step([string]$Text) { Write-Host "==> $Text" -ForegroundColor Cyan }
function Write-Ok([string]$Text) { Write-Host "    $Text" -ForegroundColor Green }
function Write-Warn2([string]$Text) { Write-Host "    $Text" -ForegroundColor Yellow }

function Get-PyVersion([string[]]$Command) {
    # Returns "3.13" style text, or "" when the interpreter does not run.
    try {
        $exe = $Command[0]
        $pre = @()
        if ($Command.Length -gt 1) { $pre = $Command[1..($Command.Length - 1)] }
        $out = & $exe @pre -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        if ($LASTEXITCODE -ne 0) { return '' }
        return ("$out").Trim()
    } catch { return '' }
}

function Test-Supported([string]$Version) {
    if (-not $Version) { return $false }
    $parts = $Version.Split('.')
    return ($parts[0] -eq '3') -and ($SupportedMinors -contains [int]$parts[1])
}

function Find-Python {
    # Returns the command (array) of a supported interpreter, or $null.
    $launchers = @('py')
    $launchers += @("$env:LOCALAPPDATA\Programs\Python\Launcher\py.exe", "$env:WINDIR\py.exe")
    foreach ($minor in $SupportedMinors) {
        foreach ($launcher in $launchers) {
            if (Get-Command $launcher -ErrorAction SilentlyContinue) {
                $cmd = @($launcher, "-3.$minor")
                if (Test-Supported (Get-PyVersion $cmd)) { return , $cmd }
            }
        }
        $direct = "$env:LOCALAPPDATA\Programs\Python\Python3$minor\python.exe"
        if ((Test-Path $direct) -and (Test-Supported (Get-PyVersion @($direct)))) { return , @($direct) }
    }
    foreach ($name in @('python', 'python3')) {
        $found = Get-Command $name -ErrorAction SilentlyContinue
        if ($found -and (Test-Supported (Get-PyVersion @($found.Source)))) { return , @($found.Source) }
    }
    return $null
}

function Install-PythonWithWinget {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw "No Python 3.12-3.14 found and winget is unavailable. Install Python 3.13 (64-bit) from https://www.python.org/downloads/ and run setup again."
    }
    Write-Step "Installing Python 3.13 with winget (per-user)"
    & winget install -e --id $WingetPythonId --scope user --silent --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) { throw "winget failed to install $WingetPythonId (exit $LASTEXITCODE)." }
}

function Remove-Venv {
    $runScript = Join-Path $Root 'run.ps1'
    if (Test-Path $runScript) { & $runScript stop | Out-Null }   # a running server locks .venv
    Remove-Item -Recurse -Force $VenvDir
}

function Get-RequirementsHash {
    $text = ''
    foreach ($name in @('requirements.txt', 'requirements-dev.txt')) {
        $file = Join-Path $Root $name
        if (Test-Path $file) { $text += [IO.File]::ReadAllText($file) }
    }
    $sha = [Security.Cryptography.SHA256]::Create()
    $bytes = $sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($text))
    return ([BitConverter]::ToString($bytes)).Replace('-', '')
}

try {
    Set-Location $Root
    New-Item -ItemType Directory -Force $StateDir | Out-Null

    # 1-2. Interpreter and virtual environment
    Write-Step 'Checking .venv'
    $venvVersion = ''
    if (Test-Path $VenvPython) { $venvVersion = Get-PyVersion @($VenvPython) }
    if ((Test-Path $VenvDir) -and ($WantRebuild -or -not (Test-Supported $venvVersion))) {
        if ($venvVersion) { Write-Warn2 ".venv uses Python $venvVersion (supported: 3.12-3.14); rebuilding it" }
        else { Write-Warn2 '.venv is broken or forced to rebuild; recreating it' }
        Remove-Venv
    }
    if (-not (Test-Path $VenvPython)) {
        $python = Find-Python
        if (-not $python) {
            Install-PythonWithWinget
            $python = Find-Python
            if (-not $python) { throw 'Python was installed but cannot be found yet. Open a new terminal and run setup again.' }
        }
        Write-Step "Creating .venv with $($python -join ' ') (Python $(Get-PyVersion $python))"
        $exe = $python[0]
        $pre = @()
        if ($python.Length -gt 1) { $pre = $python[1..($python.Length - 1)] }
        & $exe @pre -m venv $VenvDir
        if ($LASTEXITCODE -ne 0) { throw 'Creating .venv failed.' }
    }
    Write-Ok ".venv ready (Python $(Get-PyVersion @($VenvPython)))"

    # 3. Dependencies
    Write-Step 'Installing dependencies'
    & $VenvPython -m pip install --disable-pip-version-check -q --upgrade pip
    if ($LASTEXITCODE -ne 0) { throw 'Upgrading pip failed.' }
    $filtered = Join-Path $StateDir 'requirements.setup.txt'
    Get-Content (Join-Path $Root 'requirements.txt') | Where-Object { $_ -notmatch '^\s*deepfilternet' } | Set-Content $filtered
    & $VenvPython -m pip install --disable-pip-version-check -q -r $filtered
    if ($LASTEXITCODE -ne 0) { throw 'Installing requirements.txt failed (see pip output above).' }
    if ($WantDev) {
        & $VenvPython -m pip install --disable-pip-version-check -q -r (Join-Path $Root 'requirements-dev.txt')
        if ($LASTEXITCODE -ne 0) { throw 'Installing requirements-dev.txt failed.' }
    }
    Write-Ok 'Dependencies installed (deepfilternet skipped, KD-012)'

    # 4. Silero model
    Write-Step 'Checking the Silero VAD model'
    $resolve = "import sys; sys.path.insert(0, '.'); from src.dsp_nodes.speech_gate.model_asset_locator import ModelAssetLocator as L; r = L().m_resolve(''); print(r.m_get_message()); sys.exit(0 if r.m_is_ok() else 1)"
    & $VenvPython -c $resolve | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Warn2 'Model missing or wrong hash; downloading it'
        & $VenvPython (Join-Path $Root 'tools\model_fetcher\__init__.py')
        if ($LASTEXITCODE -ne 0) { throw 'Downloading the Silero model failed (network or hash mismatch).' }
    }

    # 5. End-to-end check: onnxruntime must open the verified model
    $verify = "import sys; sys.path.insert(0, '.'); import onnxruntime as ort; from src.dsp_nodes.speech_gate.model_asset_locator import ModelAssetLocator as L; r = L().m_resolve(''); assert r.m_is_ok(), r.m_get_message(); ort.InferenceSession(r.m_get_data(), providers=['CPUExecutionProvider']); print('onnxruntime ' + ort.__version__ + ', model ' + r.m_get_data())"
    $verifyOut = & $VenvPython -c $verify 2>&1
    if ($LASTEXITCODE -ne 0) { throw "Silero check failed; the speech gate would fall back to the heuristic:`n$verifyOut" }
    Write-Ok "Silero ready: $verifyOut"

    Set-Content (Join-Path $StateDir 'setup.hash') (Get-RequirementsHash)
    Write-Host ''
    Write-Host 'Setup complete. Start the server with:  .\run.ps1 --test-env' -ForegroundColor Green
    exit 0
} catch {
    Write-Host ''
    Write-Host "Setup failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
