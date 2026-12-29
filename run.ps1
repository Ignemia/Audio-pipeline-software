<#
.SYNOPSIS
    Start, stop and restart the Simply Voice server in the background (Windows).

.DESCRIPTION
    Usage: .\run.ps1 [start|stop|restart|status|logs|install-inworld|remove-inworld|install-npu|remove-npu] [options] [-- extra main.py args]

    Commands
      start     (default) start the server in the background and wait until it answers
      stop      stop the server: it gets 10 s to save, then it is ended (also one started by hand from this folder; add --port N when it
                listens on another port than 8765)
      restart   stop, re-run setup if requirements changed or a model is missing, start again
                with the same flags as last time (or with the flags given now). Use after git pull.
                Every start builds the web interface first when its sources changed, and refreshes
                the documentation deck in the background once the app is up.
      status    show whether it runs, its flags, URL and which speech-gate backend is active
      logs      show the last 60 log lines; --follow keeps streaming
      install-inworld  download the optional Inworld noise remover (NVIDIA only, several GB) into
                       .venv-inworld; remove-inworld deletes that folder again
      install-npu      let noise removal use an Intel NPU (Core Ultra 200 or newer, Windows 11
                       24H2; not tried yet); remove-npu goes back to the normal packages

    Options
      --test-env      the usual test setup: main.py -w 8765 -hl --test-env
      --port N        HTTP port (default 8765)
      --dev, --telemetry, --no-persist, --config-dir DIR, --debug-dir DIR are passed to main.py
      --setup         restart/start: always run setup.ps1 first
      --follow        logs: keep streaming

    Without --test-env the server runs with all nodes: main.py -w 8765 -hl
    State and console logs live in the git-ignored .run/ folder.

.EXAMPLE
    .\run.ps1 --test-env
    git pull; .\run.ps1 restart
#>

$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
$VenvDir = Join-Path $Root '.venv'
$VenvPython = Join-Path $VenvDir 'Scripts\python.exe'
$MainPy = Join-Path $Root 'main.py'
$StateDir = Join-Path $Root '.run'
$StateFile = Join-Path $StateDir 'server.json'
$LogFile = Join-Path $StateDir 'server.log'   # everything the app prints, errors included
$SetupHashFile = Join-Path $StateDir 'setup.hash'
$Builder = Join-Path $Root 'tools\frontend_builder\__init__.py'
$StopRequest = Join-Path $Root 'tools\stop_request\__init__.py'
$DeckLogFile = Join-Path $StateDir 'deck-build.log'
$BuildEndedWithOldOne = 3   # exit code of the builder: the earlier build stays in use
$DefaultPort = 8765
$MaxPort = 65535
$StartTimeoutS = 45
$StopTimeoutS = 10
$HttpTimeoutS = 3
$PollIntervalMs = 500
$LogTailLines = 60
$FailedStartLogLines = 30
$Commands = @('start', 'stop', 'restart', 'status', 'logs', 'install-inworld', 'remove-inworld', 'install-npu', 'remove-npu')

function Write-Info([string]$Text) { Write-Host $Text -ForegroundColor Cyan }
function Write-Bad([string]$Text) { Write-Host $Text -ForegroundColor Red }

# ---------- argument parsing ----------
$Command = 'start'
$Port = 0
$TestEnv = $false
$ForceSetup = $false
$Follow = $false
$Extra = New-Object System.Collections.Generic.List[string]
$index = 0
while ($index -lt $args.Count) {
    $argument = [string]$args[$index]
    if ($index -eq 0 -and $Commands -contains $argument) { $Command = $argument }
    elseif ($argument -eq '--test-env') { $TestEnv = $true }
    elseif ($argument -eq '--port') {
        $index++
        $number = [string]$args[$index]
        if ($number -notmatch '^[0-9]{1,5}$' -or [int]$number -lt 1 -or [int]$number -gt $MaxPort) {
            Write-Bad "run.ps1: --port needs a number from 1 to $MaxPort, not '$number'"
            exit 1
        }
        $Port = [int]$number
    }
    elseif ($argument -eq '--setup') { $ForceSetup = $true }
    elseif ($argument -eq '--follow') { $Follow = $true }
    elseif ($index -eq 0 -and $argument -notlike '-*') {
        Write-Bad "run.ps1: unknown command '$argument'. Commands: $($Commands -join ', ')"
        exit 1
    }
    elseif ($argument -ne '--') { $Extra.Add($argument) }
    $index++
}
$FlagsGiven = $TestEnv -or ($Port -gt 0) -or ($Extra.Count -gt 0)

# ---------- helpers ----------
. (Join-Path $Root 'requirements_hash.ps1')
. (Join-Path $Root 'setup_parts\search_path.ps1')

function Read-State {
    if (-not (Test-Path $StateFile)) { return $null }
    try { return Get-Content $StateFile -Raw | ConvertFrom-Json } catch { return $null }
}

function Clear-ServerPid {
    # The rest of the file stays: the next restart needs the flags.
    $state = Read-State
    if (-not $state) { return }
    $state.pid = $null
    $state | ConvertTo-Json | Set-Content $StateFile
}

function Get-ServerProcesses {
    # Every python process running this folder's main.py (launcher and real interpreter).
    # Only options may stand between Python and its script: an editor names main.py as well.
    $pattern = '^\s*("[^"]*"|\S+)(\s+-[XW]\s+\S+|\s+-\S+)*\s+"?' + [regex]::Escape($MainPy) + '"?(\s|$)'
    $found = @(Get-CimInstance Win32_Process -Filter "Name like 'python%'" -ErrorAction SilentlyContinue |
            Where-Object { $_.CommandLine -and $_.CommandLine.Replace('/', '\') -match $pattern })
    if ($found.Count -eq 0) { $found = Get-HandStartedServer }
    return , $found
}

function Get-HandStartedServer {
    # "python main.py" typed in this folder has no path in its command line. Such a server listens on
    # a known port, answers there and runs from this .venv (python.exe there starts the real one).
    $state = Read-State
    $ports = @($Port, $(if ($state) { [int]$state.port }), $DefaultPort) | Where-Object { $_ } | Select-Object -Unique
    foreach ($portNumber in $ports) {
        $owners = Get-NetTCPConnection -State Listen -LocalPort $portNumber -ErrorAction SilentlyContinue |
            Select-Object -ExpandProperty OwningProcess -Unique
        foreach ($owner in $owners) {
            $server = Get-CimInstance Win32_Process -Filter "ProcessId = $owner" -ErrorAction SilentlyContinue
            if (-not $server -or $server.CommandLine -notmatch '[\s"''](\.[\\/])?main\.py(["''\s]|$)') { continue }
            $parent = Get-CimInstance Win32_Process -Filter "ProcessId = $($server.ParentProcessId)" -ErrorAction SilentlyContinue
            $launcher = @($server, $parent) | Where-Object { $_ -and $_.ExecutablePath -eq $VenvPython }
            if ($launcher -and (Get-Health $portNumber)) {
                return , @(@($launcher) + $server | Sort-Object ProcessId -Unique)
            }
        }
    }
    return , @()
}

function Test-SetupNeeded {
    if ($ForceSetup -or -not (Test-Path $VenvPython) -or -not (Test-Path $SetupHashFile)) { return $true }
    $current = Get-SetupRecord (Test-DevRecorded $SetupHashFile)
    # An empty or unreadable file counts as changed. The quotes make a text of its $null; [string] does not.
    $recorded = "$(Get-Content $SetupHashFile -Raw -ErrorAction SilentlyContinue)"
    if ($recorded.Trim() -ne $current) { return $true }
    & $VenvPython (Join-Path $Root 'tools\model_fetcher\__init__.py') --check | Out-Null
    return $LASTEXITCODE -ne 0
}

function Invoke-Setup {
    Write-Info 'Running setup.ps1 (dependencies or models changed / missing)...'
    & (Join-Path $Root 'setup.ps1')
    if ($LASTEXITCODE -ne 0) { throw 'setup.ps1 failed; the server was not started.' }
}

function Update-WebInterface {
    # Builds the page only when its sources changed; a failed build leaves the earlier one in use.
    Update-SearchPath
    & $VenvPython $Builder webapp
    if ($LASTEXITCODE -in @(0, $BuildEndedWithOldOne)) { return }
    throw 'There is no web interface to show. Run: .\setup.ps1 --install'
}

function Start-DeckRefresh {
    # In the background and at the lowest priority: the app is up and must not notice it.
    try {
        $cmdLine = "/d /s /c `"start `"`" /low /b /wait `"$VenvPython`" `"$Builder`" deck 1>`"$DeckLogFile`" 2>&1`""
        Start-Process -FilePath "$env:ComSpec" -ArgumentList $cmdLine -WorkingDirectory $Root -WindowStyle Hidden
    } catch { Write-Info "The documentation deck was not refreshed: $($_.Exception.Message)" }
}

function Get-BaseUrl([int]$PortNumber) { return "http://127.0.0.1:$PortNumber" }

function Get-Health([int]$PortNumber) {
    # The answer of GET /api/health, or '' when the server does not answer with 200.
    try {
        $response = Invoke-WebRequest -UseBasicParsing -TimeoutSec $HttpTimeoutS "$(Get-BaseUrl $PortNumber)/api/health"
        if ($response.StatusCode -ne 200) { return '' }
        return [string]$response.Content
    } catch { return '' }
}

function Get-SpeechGateBackend([string]$HealthAnswer) {
    # The first speech gate of the health answer.
    if (-not $HealthAnswer) { return 'unknown (health not reachable)' }
    try {
        $gate = @(($HealthAnswer | ConvertFrom-Json).data.vad.nodes)[0]
        if (-not $gate.backend) { return 'unknown (speech gate not in the chain?)' }
        $loaded = if ($gate.model_loaded) { 'true' } else { 'false' }
        return "$($gate.backend) (model_loaded: $loaded)"
    } catch { return 'unknown (health answer not readable)' }
}

function Get-LogWriter([object[]]$Servers) {
    # The id of the cmd.exe that writes the log, or nothing. The saved number outlives a crash of the
    # PC and may belong to another program by now, so it counts only for an older parent of a server.
    $state = Read-State
    if (-not $state -or -not $state.pid) { return }
    $child = $Servers | Where-Object { $_.ParentProcessId -eq $state.pid } | Select-Object -First 1
    if (-not $child) { return }
    $writer = Get-CimInstance Win32_Process -Filter "ProcessId = $([int]$state.pid)" -ErrorAction SilentlyContinue
    if ($writer -and $writer.Name -eq 'cmd.exe' -and $writer.CreationDate -le $child.CreationDate) { return [int]$state.pid }
}

function Send-StopRequest([object[]]$Servers) {
    # Ctrl+Break in the hidden console of the server. False when it runs in somebody's terminal.
    if (-not (Test-Path $VenvPython) -or -not (Test-Path $StopRequest)) { return $false }
    $ids = @($Servers | ForEach-Object { [int]$_.ProcessId }) + @(Get-LogWriter $Servers)
    & $VenvPython $StopRequest $ids | Out-Null
    return $LASTEXITCODE -eq 0
}

function Wait-ServerEnd([int[]]$ServerIds) {
    $deadline = (Get-Date).AddSeconds($StopTimeoutS)
    while ((Get-Process -Id $ServerIds -ErrorAction SilentlyContinue) -and (Get-Date) -lt $deadline) { Start-Sleep -Milliseconds $PollIntervalMs }
}

function Stop-Server {
    $procs = Get-ServerProcesses
    if ($procs.Count -eq 0) {
        Write-Info 'Server is not running.'
        Clear-ServerPid
        return
    }
    $ids = @($procs | ForEach-Object { [int]$_.ProcessId })
    # First the clean way: the app then writes its settings, its log and a running recording.
    if (Send-StopRequest $procs) { Wait-ServerEnd $ids }
    foreach ($process in $procs) {
        if (-not (Get-Process -Id $process.ProcessId -ErrorAction SilentlyContinue)) { continue }
        # /T: the venv python.exe is a redirector whose child is the real interpreter.
        # The child may already be gone with its parent; PowerShell 5.1 would turn that stderr into an error.
        & "$env:ComSpec" /d /c "taskkill /PID $($process.ProcessId) /T /F >nul 2>&1"
    }
    Wait-ServerEnd $ids
    $left = @(Get-Process -Id $ids -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
    if ($left.Count -gt 0) {
        throw "The server still runs $StopTimeoutS s after it was told to end (pid $($left -join ', ')). End it in Task Manager or restart Windows."
    }
    Clear-ServerPid
    Write-Info "Server stopped ($($procs.Count) process(es))."
}

function Get-MainArgs([int]$PortNumber, [bool]$UseTestEnv, [string[]]$More) {
    # The arguments main.py gets for a port, the test flag and the extra arguments.
    $mainArgs = @('-w', "$PortNumber", '-hl')
    if ($UseTestEnv) { $mainArgs += '--test-env' }
    if ($More) { $mainArgs += $More }
    return $mainArgs
}

function ConvertTo-CmdArgument([string]$Text) {
    # One argument inside the cmd.exe line: quotes keep spaces, & and the like as they are.
    if ($Text -match '["%]') { throw "The argument '$Text' cannot be passed on: it holds a quote or a percent sign." }
    # A backslash before the closing quote would escape it, so the last ones are doubled.
    return '"' + ($Text -replace '(\\+)$', '$1$1') + '"'
}

function Start-Server([int]$PortNumber, [bool]$UseTestEnv, [string[]]$More) {
    if ((Get-ServerProcesses).Count -gt 0) {
        Write-Info 'Server is already running. Use: .\run.ps1 restart'
        Show-Status
        return
    }
    $mainArgs = Get-MainArgs $PortNumber $UseTestEnv $More
    $quoted = ($mainArgs | ForEach-Object { ConvertTo-CmdArgument $_ }) -join ' '
    if (Test-SetupNeeded) { Invoke-Setup }
    if (-not (Test-Path $VenvPython)) {
        Write-Info 'Setup ended without an installation in this folder, so there is nothing to start here.'
        return
    }
    if (Get-Health $PortNumber) { throw "Port $PortNumber already answers; another server is running there. Stop it or use --port." }
    Update-WebInterface

    New-Item -ItemType Directory -Force $StateDir | Out-Null
    if (Test-Path $LogFile) { Move-Item -Force $LogFile "$LogFile.1" }
    # cmd.exe does the redirection: Start-Process -Redirect* would let the server inherit the
    # caller's stdout pipe, and anything capturing run.ps1's output would then wait forever.
    $cmdLine = "/d /s /c `"`"$VenvPython`" `"$MainPy`" $quoted 1>`"$LogFile`" 2>&1`""
    $env:PYTHONUNBUFFERED = '1'
    # The log is a file: without this, Python writes it in the old Windows code page.
    $env:PYTHONIOENCODING = 'utf-8'
    $proc = Start-Process -FilePath "$env:ComSpec" -ArgumentList $cmdLine -WorkingDirectory $Root -WindowStyle Hidden -PassThru
    $record = [ordered]@{
        pid      = $proc.Id
        port     = $PortNumber
        test_env = $UseTestEnv
        extra    = @($More)
        started  = (Get-Date).ToString('s')
    }
    [pscustomobject]$record | ConvertTo-Json | Set-Content $StateFile

    Write-Info "Starting: python main.py $($mainArgs -join ' ')"
    $deadline = (Get-Date).AddSeconds($StartTimeoutS)
    while ((Get-Date) -lt $deadline) {
        if (Get-Health $PortNumber) {
            Write-Host "Server is up: $(Get-BaseUrl $PortNumber)" -ForegroundColor Green
            Show-Status
            Start-DeckRefresh
            return
        }
        if ($proc.HasExited) { break }
        Start-Sleep -Milliseconds $PollIntervalMs
    }
    Write-Bad "Server did not come up within $StartTimeoutS s. Last log lines:"
    Get-Content $LogFile -Encoding utf8 -Tail $FailedStartLogLines -ErrorAction SilentlyContinue
    Stop-Server
    throw 'Start failed.'
}

function Show-Status {
    $procs = Get-ServerProcesses
    $state = Read-State
    if ($procs.Count -eq 0) {
        Write-Host 'Status : stopped'
        return
    }
    if ($state -and -not $state.pid) { $state = $null }   # the flags of an earlier start
    $portNumber = $DefaultPort
    if ($state) { $portNumber = [int]$state.port }
    elseif ($Port -gt 0) { $portNumber = $Port }
    Write-Host "Status : running (pid $(($procs | ForEach-Object { $_.ProcessId }) -join ', '))"
    if ($state) {
        $mainArgs = Get-MainArgs ([int]$state.port) ([bool]$state.test_env) @($state.extra)
        Write-Host "Flags  : main.py $($mainArgs -join ' ')"
    } else {
        Write-Host 'Flags  : unknown (started outside run.ps1)'
    }
    $health = Get-Health $portNumber
    Write-Host "URL    : $(Get-BaseUrl $portNumber)  (healthy: $([bool]$health))"
    Write-Host "VAD    : $(Get-SpeechGateBackend $health)"
    Write-Host "Logs   : .\run.ps1 logs   ($LogFile)"
}

# ---------- dispatch ----------
try {
    Set-Location $Root
    $state = Read-State
    switch ($Command) {
        'start' {
            $portNumber = $DefaultPort
            if ($Port -gt 0) { $portNumber = $Port }
            Start-Server $portNumber $TestEnv $Extra.ToArray()
        }
        'stop' { Stop-Server }
        'restart' {
            $portNumber = $DefaultPort
            $useTest = $TestEnv
            $more = $Extra.ToArray()
            if (-not $FlagsGiven -and $state) {
                $portNumber = [int]$state.port
                $useTest = [bool]$state.test_env
                $more = @($state.extra)
            } elseif ($Port -gt 0) { $portNumber = $Port }
            Stop-Server
            Start-Server $portNumber $useTest $more
        }
        'status' { Show-Status }
        { $_ -in 'install-inworld', 'remove-inworld' } {
            if (-not (Test-Path $VenvPython)) { throw 'Run setup.ps1 first.' }
            & $VenvPython (Join-Path $Root 'tools\inworld_runtime\__init__.py') $Command.Split('-')[0]
            if ($LASTEXITCODE -ne 0) { throw "$Command failed." }
        }
        { $_ -in 'install-npu', 'remove-npu' } {
            if (-not (Test-Path $VenvPython)) { throw 'Run setup.ps1 first.' }
            if (Get-ServerProcesses) { throw 'Stop the server first (run.ps1 stop); its packages are replaced.' }
            & $VenvPython (Join-Path $Root 'tools\npu_runtime\__init__.py') $Command.Split('-')[0]
            if ($LASTEXITCODE -ne 0) { throw "$Command failed." }
        }
        'logs' {
            if (-not (Test-Path $LogFile)) { throw "There is no log yet: $LogFile" }
            Write-Info "--- $LogFile"
            Get-Content $LogFile -Encoding utf8 -Tail $LogTailLines -Wait:$Follow
        }
    }
    exit 0
} catch {
    Write-Bad "run.ps1: $($_.Exception.Message)"
    exit 1
}
