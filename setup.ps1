<#
.SYNOPSIS
    One-shot Simply Voice setup for Windows: programs, .venv, dependencies, models, web interface.

.DESCRIPTION
    Safe to run again at any time (for example after every git pull). When Python or Node.js is
    missing, it asks how to go on; the options --install, --manual and --docker answer that before.
    Without a terminal it never asks. Steps:
      1. Find Python 3.12-3.14 (py launcher, then PATH) and Node.js 22.18 or later.
      2. Create .venv, or rebuild it when it is broken or on an unsupported Python version.
         A .venv that is a link to another folder is never deleted or rebuilt.
      3. Install the packages at the exact versions and checksums of requirements.lock.
      4. Download the speech model (Silero VAD) and the AI Denoise models (DPDFNet, FastEnhancer),
         about 31 MB, into assets/models/; verified copies are kept.
      5. Check that onnxruntime opens the speech model, so the speech gate runs Silero instead of
         the loudness heuristic.
      6. Build the web interface and the documentation deck, each only when its sources changed.

    The optional Inworld and NPU extras are not installed; see run.ps1.

.EXAMPLE
    .\setup.ps1            # runtime setup
    .\setup.ps1 --dev      # also install test/lint tools (requirements-dev.lock) and switch the commit hook on;
                           # later runs without --dev keep the tools up to date
    .\setup.ps1 --rebuild  # delete and recreate .venv
    .\setup.ps1 --install  # install missing programs with winget first; it may ask about licences
    .\setup.ps1 --manual   # only list what is missing and where to get it
    .\setup.ps1 --docker   # only explain how the app runs in Docker on Windows

    If scripts are blocked: powershell -ExecutionPolicy Bypass -File .\setup.ps1
#>

$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
$VenvDir = Join-Path $Root '.venv'
$VenvPython = Join-Path $VenvDir 'Scripts\python.exe'
$StateDir = Join-Path $Root '.run'
$SetupHashFile = Join-Path $StateDir 'setup.hash'
$WebInterface = Join-Path $Root 'frontend\webapp\dist\index.html'
$HooksDir = '.githooks'        # the tracked commit gate
$SupportedMinors = @(13, 14, 12)   # preference order; all are CI-gated
$MinorBounds = $SupportedMinors | Measure-Object -Minimum -Maximum
$SupportedRange = "3.$($MinorBounds.Minimum)-3.$($MinorBounds.Maximum)"
$PythonSystem = 'win-amd64'     # what sysconfig.get_platform() says; also right on an ARM computer
$WingetVcRedistId = 'Microsoft.VCRedist.2015+.x64'
$VcRedistUrl = 'https://aka.ms/vs/17/release/vc_redist.x64.exe'
$OnlyDenoiseModelsMissing = 3  # exit code of tools/model_fetcher: the app can download them later
$BuildEndedWithOldOne = 3      # exit code of tools/frontend_builder: the earlier build stays in use

$Paths = @('--install', '--manual', '--docker')
$Options = @('--dev', '--rebuild') + $Paths
$unknown = @($args | Where-Object { $Options -notcontains $_ })
if ($unknown.Count -gt 0) {
    Write-Host "Unknown option: $($unknown -join ' '). Valid: $($Options -join ', ')" -ForegroundColor Red
    exit 2
}
$WantDev = $args -contains '--dev'
$WantRebuild = $args -contains '--rebuild'
$chosen = @($args | Where-Object { $Paths -contains $_ } | Select-Object -Unique)
if ($chosen.Count -gt 1) {
    Write-Host "Choose only one of $($chosen -join ', ')." -ForegroundColor Red
    exit 2
}

. (Join-Path $Root 'requirements_hash.ps1')
. (Join-Path $Root 'setup_parts\search_path.ps1')
. (Join-Path $Root 'setup_parts\setup_paths.ps1')

function Write-Step([string]$Text) { Write-Host "==> $Text" -ForegroundColor Cyan }
function Write-Ok([string]$Text) { Write-Host "    $Text" -ForegroundColor Green }
function Write-Notice([string]$Text) { Write-Host "    $Text" -ForegroundColor Yellow }

function Get-PyVersion([string[]]$Command) {
    # Returns "3.13" style text, or "" when the interpreter does not run. A 32-bit or ARM one adds its
    # system ("3.13 win32"), so it is not supported: onnxruntime-directml has packages for x64 only.
    $old = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'   # a stderr warning must not hide a working interpreter
    try {
        $exe = $Command[0]
        $pre = @()
        if ($Command.Length -gt 1) { $pre = $Command[1..($Command.Length - 1)] }
        $code = "import sys, sysconfig; print('%d.%d' % sys.version_info[:2], sysconfig.get_platform())"
        $out = & $exe @pre -c $code 2>$null
        if ($LASTEXITCODE -ne 0) { return '' }
        return ("$out").Trim() -replace " $PythonSystem`$", ''
    } catch { return '' } finally { $ErrorActionPreference = $old }
}

function Test-Supported([string]$Version) {
    return ($Version -match '^3\.(\d+)$') -and ($SupportedMinors -contains [int]$Matches[1])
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

function Invoke-Captured([string]$Exe, [string[]]$ArgList) {
    # Runs a native command and returns @{ Code; Text } with stdout+stderr as plain text.
    # Windows PowerShell 5.1 turns the first stderr line into a terminating error under
    # ErrorActionPreference=Stop when 2>&1 is used, which would hide the rest of a traceback.
    $old = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $lines = & $Exe @ArgList 2>&1 | ForEach-Object { "$_" }
        return @{ Code = $LASTEXITCODE; Text = (($lines | Where-Object { $_ -ne $null }) -join "`n").Trim() }
    } finally { $ErrorActionPreference = $old }
}

function Test-Pip([string]$Python) {
    # An interrupted "-m venv" leaves a Python that runs but has no pip, and setup needs pip.
    return (Invoke-Captured $Python @('-m', 'pip', '--version')).Code -eq 0
}

function Test-VcRuntime {
    # onnxruntime needs the Microsoft Visual C++ 2015-2022 runtime; Python ships only part of it.
    foreach ($dll in @('msvcp140.dll', 'vcruntime140.dll', 'vcruntime140_1.dll')) {
        if (-not (Test-Path (Join-Path "$env:WINDIR\System32" $dll))) { return $false }
    }
    return $true
}

function Install-VcRuntime {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw "The Microsoft Visual C++ runtime that onnxruntime needs is missing and winget is unavailable. Install it from $VcRedistUrl and run setup again."
    }
    Write-Step 'Installing the Microsoft Visual C++ runtime for onnxruntime (winget; Windows may ask for admin rights)'
    Install-WithWinget $WingetVcRedistId
    # A non-zero code can also mean "already installed"; the caller re-checks onnxruntime.
}

function Get-LinkTarget([string]$Path) {
    # Returns where a linked folder points, or "" when it is a real folder or absent.
    $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
    if (-not $item -or $item.LinkType -notin @('Junction', 'SymbolicLink')) { return '' }
    return "$($item.Target)"
}

function Remove-Venv {
    $runScript = Join-Path $Root 'run.ps1'
    if (Test-Path $runScript) { & $runScript stop | Out-Null }   # a running server locks .venv
    Remove-Item -Recurse -Force $VenvDir
}

function Enable-CommitHook {
    # --dev switches the tracked commit gate on. A hook or hooks folder of your own stays.
    if (-not (Get-Command git -ErrorAction SilentlyContinue) -or -not (Test-Path (Join-Path $Root '.git'))) { return }
    $current = "$(git -C $Root config --get core.hooksPath)"
    if ($current -eq $HooksDir) { return }
    if ($current -or (Test-Path (Join-Path "$(git -C $Root rev-parse --git-path hooks)" 'pre-commit'))) {
        Write-Notice "Your own git hook stays. To use the repository's gate: git config core.hooksPath $HooksDir"
        return
    }
    git -C $Root config core.hooksPath $HooksDir
    if ($LASTEXITCODE -ne 0) { throw 'Switching the commit hook on failed.' }
    Write-Ok "Commit hook on (core.hooksPath $HooksDir)"
}

try {
    Set-Location $Root
    New-Item -ItemType Directory -Force $StateDir | Out-Null
    Update-SearchPath

    # 1. What this computer lacks, and how the user wants to get it
    $venvVersion = ''
    if (Test-Path $VenvPython) { $venvVersion = Get-PyVersion @($VenvPython) }
    $venvUsable = (Test-Supported $venvVersion) -and (Test-Pip $VenvPython)
    $needsPython = $WantRebuild -or -not $venvUsable
    $missing = Get-MissingPrograms $needsPython
    if ($chosen.Count -eq 0 -and $missing.Count -gt 0 -and (Test-Terminal)) {
        $chosen = @(Select-SetupPath $missing)
        if (-not $chosen[0]) { Write-Host 'Stopped; nothing was changed.'; exit 1 }
    }
    if ($chosen -contains '--manual') {
        Show-ManualPath $missing
        exit [int]($missing.Count -gt 0)
    }
    if ($chosen -contains '--docker') {
        if (-not (Test-DockerWorks)) { throw 'Docker does not answer. Start Docker Desktop first, or use: .\setup.ps1 --install' }
        Show-DockerPath
        exit 0
    }
    if ($chosen -contains '--install') {
        Install-Missing $missing
        $missing = Get-MissingPrograms $needsPython
    }

    # 2. Virtual environment
    Write-Step 'Checking .venv'
    $venvLink = Get-LinkTarget $VenvDir
    if ($venvLink) {
        # Deleting through a link would empty a folder that another checkout may be using.
        if ($WantRebuild -or -not $venvUsable) {
            throw ".venv is a link to $venvLink, so setup will not delete or rebuild it. To give this folder its own .venv, remove only the link (cmd /c rmdir `"$VenvDir`") and run setup again."
        }
        Write-Notice ".venv is a link to $venvLink; packages are installed there, for every folder that uses it"
    }
    if ((Test-Path $VenvDir) -and ($WantRebuild -or -not $venvUsable)) {
        if ($WantRebuild) { Write-Notice 'Rebuilding .venv as asked (--rebuild)' }
        elseif ($venvVersion -and -not (Test-Supported $venvVersion)) { Write-Notice ".venv uses Python $venvVersion (supported: $SupportedRange, 64-bit x64); rebuilding it" }
        else { Write-Notice '.venv is broken; recreating it' }
        Remove-Venv
    }
    if (-not (Test-Path $VenvPython)) {
        $python = Find-Python
        if (-not $python) {
            throw "No Python $SupportedRange found. Get it with .\setup.ps1 --install, or see .\setup.ps1 --manual"
        }
        Write-Step "Creating .venv with $($python -join ' ') (Python $(Get-PyVersion $python))"
        $exe = $python[0]
        $pre = @()
        if ($python.Length -gt 1) { $pre = $python[1..($python.Length - 1)] }
        & $exe @pre -m venv $VenvDir
        if ($LASTEXITCODE -ne 0) {
            if (Test-Path $VenvDir) { Remove-Item -Recurse -Force $VenvDir }   # a half-made one would be kept next time
            throw 'Creating .venv failed.'
        }
    }
    Write-Ok ".venv ready (Python $(Get-PyVersion @($VenvPython)))"

    if ($missing.Count -gt 0 -and -not (Test-Path $WebInterface)) {
        # Before the downloads: without Node.js there would be no page to open at the end.
        throw "Node.js $NodeMinimum or later is needed to build the web interface. Get it with .\setup.ps1 --install, or see .\setup.ps1 --manual"
    }

    # 3. Dependencies
    Write-Step 'Installing dependencies'
    # pip refuses a download whose checksum the lock file does not name.
    $install = @('-m', 'pip', 'install', '--disable-pip-version-check', '--require-hashes')
    & $VenvPython @install -q -r (Join-Path $Root 'requirements-pip.lock')
    if ($LASTEXITCODE -ne 0) { throw 'Installing pip failed.' }
    # Windows uses onnxruntime-directml. An older plain onnxruntime shares its files, so remove both first.
    $old = Invoke-Captured $VenvPython @('-m', 'pip', 'show', 'onnxruntime')
    if ($old.Code -eq 0) {
        & $VenvPython -m pip uninstall --disable-pip-version-check -q -y onnxruntime onnxruntime-directml
        if ($LASTEXITCODE -ne 0) { throw 'Removing the old onnxruntime package failed.' }
    }
    # "run.ps1 install-npu" swapped in onnxruntime-windowsml, which shares those files as well: keep it.
    $npu = Invoke-Captured $VenvPython @('-m', 'pip', 'show', 'onnxruntime-windowsml')
    $requirements = Join-Path $Root 'requirements.lock'
    if ($npu.Code -eq 0) {
        # A package of the lock file is its line and the indented checksum lines below it.
        $skip = $false
        $lines = foreach ($line in Get-Content $requirements) {
            if ($line -notmatch '^\s') { $skip = $line -match '^onnxruntime' }
            if (-not $skip) { $line }
        }
        $requirements = Join-Path $StateDir 'requirements-without-onnxruntime.lock'
        Set-Content $requirements $lines
    }
    & $VenvPython @install -q -r $requirements
    if ($LASTEXITCODE -ne 0) { throw 'Installing requirements.lock failed (see pip output above).' }
    # The tools of an earlier --dev stay up to date, also when run.ps1 starts this script.
    $withDev = $WantDev -or (-not $WantRebuild -and (Test-DevRecorded $SetupHashFile))
    if ($withDev) {
        & $VenvPython @install -q -r (Join-Path $Root 'requirements-dev.lock')
        if ($LASTEXITCODE -ne 0) { throw 'Installing requirements-dev.lock failed.' }
    }
    if ($WantDev) { Enable-CommitHook }
    if ($npu.Code -eq 0) {
        $pins = Invoke-Captured $VenvPython ($install + @('--dry-run', '-r', (Join-Path $Root 'requirements-npu.lock')))
        if ($pins.Code -ne 0 -or $pins.Text -match 'Would install') {
            Write-Step 'Updating the NPU packages'
            & $VenvPython (Join-Path $Root 'tools\npu_runtime\__init__.py') install
            if ($LASTEXITCODE -ne 0) { Write-Notice 'The NPU packages could not be updated. Try: .\run.ps1 install-npu' }
        }
    }
    Write-Ok 'Dependencies installed'

    # 4. Speech and AI denoise models.
    Write-Step 'Checking the speech and AI Denoise models'
    & $VenvPython (Join-Path $Root 'tools\model_fetcher\__init__.py') --all
    $modelsCode = $LASTEXITCODE
    if ($modelsCode -eq $OnlyDenoiseModelsMissing) {
        Write-Notice 'Some AI Denoise models could not be downloaded. Run setup again, or download them in the app.'
    } elseif ($modelsCode -ne 0) {
        throw 'Downloading the Silero model failed (network or hash mismatch).'
    } else {
        Write-Ok 'Models ready'
    }

    # 5. End-to-end check: onnxruntime must open the verified model
    $verify = @((Join-Path $Root 'tools\model_fetcher\__init__.py'), '--verify')
    if (-not (Test-VcRuntime)) { Install-VcRuntime }
    $check = Invoke-Captured $VenvPython $verify
    if ($check.Code -ne 0 -and $check.Text -match 'DLL load failed|onnxruntime_pybind11_state') {
        Write-Notice 'onnxruntime cannot load its native DLLs; installing or repairing the Visual C++ runtime'
        Install-VcRuntime
        $check = Invoke-Captured $VenvPython $verify
    }
    if ($check.Code -ne 0) {
        $hint = ''
        if ($check.Text -match 'DLL load failed') { $hint = "`nThe Visual C++ runtime is still missing or broken: install $VcRedistUrl, reboot if it asks, then run setup again." }
        throw "Silero check failed; the speech gate would fall back to the heuristic. Python said:`n$($check.Text)$hint"
    }
    Write-Ok "Silero ready: $($check.Text)"

    # 6. Web interface and documentation deck
    Write-Step 'Checking the web interface and the documentation deck'
    $builder = Join-Path $Root 'tools\frontend_builder\__init__.py'
    & $VenvPython $builder webapp
    if ($LASTEXITCODE -notin @(0, $BuildEndedWithOldOne)) { throw 'The web interface could not be built (see above).' }
    & $VenvPython $builder deck
    if ($LASTEXITCODE -ne 0) { Write-Notice 'The app works without the new documentation deck.' }

    # Written beside it first, so a crash leaves no half-written record.
    Set-Content "$SetupHashFile.new" (Get-SetupRecord $withDev)
    Move-Item "$SetupHashFile.new" $SetupHashFile -Force
    Write-Host ''
    Write-Host 'Setup complete. Start the server with:  .\run.ps1 --test-env' -ForegroundColor Green
    Write-Host 'Optional extras that setup does not install:'
    Write-Host '  .\run.ps1 install-inworld   Inworld noise remover: NVIDIA only, several GB, its own licence'
    Write-Host '  .\run.ps1 install-npu       noise removal on an Intel NPU (not tried yet)'
    exit 0
} catch {
    Write-Host ''
    Write-Host "Setup failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
