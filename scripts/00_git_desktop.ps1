param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]] $GitArgs
)

$desktopRoot = Join-Path $env:LOCALAPPDATA "GitHubDesktop"

if (-not (Test-Path $desktopRoot)) {
    throw "GitHub Desktop folder not found: $desktopRoot"
}

$appDirs = Get-ChildItem -Path $desktopRoot -Directory -Filter "app-*" |
    Sort-Object Name -Descending

foreach ($appDir in $appDirs) {
    $candidate = Join-Path $appDir.FullName "resources\app\git\cmd\git.exe"
    if (Test-Path $candidate) {
        & $candidate @GitArgs
        exit $LASTEXITCODE
    }
}

throw "GitHub Desktop bundled git.exe was not found under $desktopRoot"
