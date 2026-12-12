<#
.SYNOPSIS
    Stop the ResonantAudio server started by run.ps1 (or by hand from this folder).

.DESCRIPTION
    Same as: .\run.ps1 stop
    Finds every python process running this folder's main.py and ends it with its children.
#>

& (Join-Path $PSScriptRoot 'run.ps1') stop
exit $LASTEXITCODE
