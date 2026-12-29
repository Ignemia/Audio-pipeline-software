# Dot-sourced by setup.ps1 and run.ps1, so both compare the same record. Needs $Root and $VenvDir.
# requirements_hash.sh is the same for Linux and macOS.

function Test-NpuPackages {
    # "run.ps1 install-npu" put this package in the place of onnxruntime-directml.
    return Test-Path (Join-Path $VenvDir 'Lib\site-packages\onnxruntime_windowsml-*.dist-info')
}

function Get-SetupRecord([bool]$WithDev) {
    # The hash of the requirements files that setup installs from, then their names: this shows
    # whether --dev was used, and a change in a file that is not installed starts no setup.
    $names = @('requirements.txt')
    if ($WithDev) { $names += 'requirements-dev.txt' }
    if (Test-NpuPackages) { $names += 'requirements-npu.txt' }
    $text = ''
    foreach ($name in $names) {
        $file = Join-Path $Root $name
        if (Test-Path $file) { $text += [IO.File]::ReadAllText($file) }
    }
    $sha = [Security.Cryptography.SHA256]::Create()
    $bytes = $sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($text))
    return "$(([BitConverter]::ToString($bytes)).Replace('-', '')) $($names -join ' ')"
}

function Test-DevRecorded([string]$RecordFile) {
    # Whether the last setup installed the test and lint tools too.
    return [bool](Select-String -LiteralPath $RecordFile -SimpleMatch 'requirements-dev.txt' -Quiet -ErrorAction SilentlyContinue)
}
