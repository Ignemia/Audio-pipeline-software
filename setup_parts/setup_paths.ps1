# Dot-sourced by setup.ps1: what is missing on this computer, and the three ways to get it.
# setup_paths.sh and setup_docker.sh are the same for Linux and macOS.
# Needs $SupportedRange, Get-PyVersion, Find-Python, Write-Step,
# Write-Ok, Write-Notice, Invoke-Captured, Update-SearchPath.

$NodeMinimum = '22.18'   # as "engines" in frontend/webapp/package.json
$MenuAttempts = 3
# As in docker-compose.yml: the first one that is set.
$DockerPort = @($env:SIMPLY_VOICE_HTTP_PORT, $env:RESONANT_HTTP_PORT, 8765) | Where-Object { $_ } | Select-Object -First 1
# A further tool is one more entry here and one more check in Get-MissingPrograms.
$Programs = @{
    Python = @{
        Name = 'Python'; Needed = "$SupportedRange (64-bit, x64)"; Url = 'https://www.python.org/downloads/'
        WingetId = 'Python.Python.3.13'; WingetOptions = @('--scope', 'user', '--architecture', 'x64')
    }
    Node   = @{
        Name = 'Node.js'; Needed = "$NodeMinimum or later"; Url = 'https://nodejs.org/en/download'
        WingetId = 'OpenJS.NodeJS.LTS'; WingetOptions = @()
    }
}

function Test-Terminal {
    # Whether somebody can answer: not in CI, and not when input or output is a pipe or file.
    if ($env:CI -or -not [Environment]::UserInteractive) { return $false }
    return -not ([Console]::IsInputRedirected -or [Console]::IsOutputRedirected)
}

function Get-NodeVersion {
    # Returns "22.18.0" style text, or "" when Node.js or its npm is missing.
    $old = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        if (-not (Get-Command node -ErrorAction SilentlyContinue)) { return '' }
        if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { return '' }
        $out = & node --version 2>$null
        if ($LASTEXITCODE -ne 0) { return '' }
        return ("$out").Trim().TrimStart('v')
    } catch { return '' } finally { $ErrorActionPreference = $old }
}

function Test-NodeSupported([string]$Version) {
    if ($Version -notmatch '^(\d+\.\d+)') { return $false }
    return [version]$Matches[1] -ge [version]$NodeMinimum
}

function Get-MissingPrograms([bool]$NeedsPython) {
    # The entries of $Programs that this computer lacks, each with the unusable version it has.
    $missing = @()
    if ($NeedsPython -and -not (Find-Python)) {
        $missing += $Programs.Python + @{ Found = Get-PyVersion @('python') }
    }
    $node = Get-NodeVersion
    if (-not (Test-NodeSupported $node)) { $missing += $Programs.Node + @{ Found = $node } }
    return , $missing
}

function Show-Missing([object[]]$Missing, [bool]$WithUrl) {
    foreach ($program in $Missing) {
        $found = if ($program.Found) { "found: $($program.Found)" } else { 'not found' }
        Write-Host "  $($program.Name) $($program.Needed)   ($found)"
        if ($WithUrl) { Write-Host "    $($program.Url)" }
    }
}

function Test-DockerWorks {
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { return $false }
    return (Invoke-Captured 'docker' @('info')).Code -eq 0 -and (Invoke-Captured 'docker' @('compose', 'version')).Code -eq 0
}

function Select-SetupPath([object[]]$Missing) {
    # Asks how to go on. Returns --install, --manual, --docker or "" to stop.
    $withDocker = Test-DockerWorks
    Write-Host ''
    Write-Host 'This computer lacks:' -ForegroundColor Yellow
    Show-Missing $Missing $false
    Write-Host 'How do you want to go on?'
    Write-Host '  i  Install it for me with winget (recommended)'
    Write-Host '  m  Only show me what to install'
    if ($withDocker) { Write-Host '  d  Run the app in Docker instead (on Windows with limits, which are shown first)' }
    Write-Host '  q  Stop'
    for ($attempt = 1; $attempt -le $MenuAttempts; $attempt++) {
        switch ("$(Read-Host 'Your choice')".Trim()) {
            'i' { return '--install' }
            'm' { return '--manual' }
            'd' { if ($withDocker) { return '--docker' } }
            'q' { return '' }
        }
    }
    return ''
}

function Show-ManualPath([object[]]$Missing) {
    if ($Missing.Count -eq 0) { Write-Ok 'Nothing is missing. Go on with: .\setup.ps1'; return }
    Write-Step 'Install these programs yourself'
    Show-Missing $Missing $true
    Write-Host 'Then open a new terminal here and run: .\setup.ps1'
}

function Show-DockerPath {
    # Docker Desktop runs in a virtual machine, which has no direct way to the sound devices.
    Write-Step 'The app in Docker on Windows'
    Write-Host '  Its limits here:'
    Write-Host '  - it hears only the default microphone and plays only to the default speakers of Windows,'
    Write-Host '    through WSLg; you cannot choose a single microphone or a virtual cable'
    Write-Host '  - echo cancelling does not work, because the speaker sound cannot be read'
    Write-Host '  Recommended instead: .\setup.ps1 --install' -ForegroundColor Green
    Write-Host ''
    Write-Host '  To use it all the same, in a WSL terminal in this folder:'
    Write-Host '    start   docker compose -f docker-compose.yml -f docker-compose.wslg.yml up -d --build app'
    Write-Host "    open    http://127.0.0.1:$DockerPort/"
    Write-Host '    stop    docker compose stop app'
}

function Install-WithWinget([string]$Id, [string[]]$MoreOptions = @()) {
    # winget shows its licence questions here and the user answers them: call this as a statement
    # of its own, because a caught or piped output would hide the question.
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw "winget is not available, so $Id cannot be installed for you. See: .\setup.ps1 --manual"
    }
    & winget install -e --id $Id --source winget @MoreOptions
    if ($LASTEXITCODE -ne 0) { Write-Notice "winget ended with code $LASTEXITCODE for $Id" }
}

function Install-Missing([object[]]$Missing) {
    # The caller looks again afterwards: winget also reports "already installed" as a failure.
    if ($Missing.Count -eq 0) { Write-Ok 'Nothing to install'; return }
    Write-Step 'Installing with winget'
    Show-Missing $Missing $false
    Write-Notice 'winget may ask you to accept licence terms, and Windows for admin rights.'
    Write-Notice 'Answer here and keep this window open until setup is complete.'
    foreach ($program in $Missing) { Install-WithWinget $program.WingetId $program.WingetOptions }
    Update-SearchPath
}
