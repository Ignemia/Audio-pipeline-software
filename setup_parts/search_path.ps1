# Dot-sourced by setup.ps1 and run.ps1: finds programs that were installed after this terminal opened.

function Update-SearchPath {
    # Windows gives a new PATH to new terminals only; add the folders that this one does not have yet.
    $known = @($env:Path -split ';' | Where-Object { $_ } | ForEach-Object { $_.TrimEnd('\') })
    foreach ($scope in @('Machine', 'User')) {
        $registered = [Environment]::GetEnvironmentVariable('Path', $scope)
        foreach ($folder in @("$registered" -split ';' | Where-Object { $_ })) {
            if ($known -notcontains $folder.TrimEnd('\')) {
                $env:Path = "$($env:Path.TrimEnd(';'));$folder"
                $known += $folder.TrimEnd('\')
            }
        }
    }
}
