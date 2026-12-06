[CmdletBinding()]
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Arguments
)

$ErrorActionPreference = 'Stop'

if ($Arguments.Count -ne 0) {
    [Console]::Error.WriteLine('Usage: install.ps1')
    exit 2
}

$uvCommand = Get-Command uv -CommandType Application -ErrorAction SilentlyContinue |
    Select-Object -First 1
if ($null -ne $uvCommand) {
    Write-Output 'Using existing uv.'
} else {
    Write-Output 'Installing uv through Astral.'
    irm https://astral.sh/uv/install.ps1 | iex

    $uvInstallDirectory = if ($env:UV_INSTALL_DIR) {
        $env:UV_INSTALL_DIR
    } else {
        Join-Path $HOME '.local/bin'
    }
    $env:PATH = "$uvInstallDirectory$([IO.Path]::PathSeparator)$env:PATH"
    $uvCommand = Get-Command uv -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($null -eq $uvCommand) {
        [Console]::Error.WriteLine(
            "Astral installed uv, but no executable was found in $uvInstallDirectory."
        )
        exit 1
    }
}

$savedErrorActionPreference = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
& $uvCommand.Source tool install specle
$uvExitCode = $LASTEXITCODE
$ErrorActionPreference = $savedErrorActionPreference
if ($uvExitCode -ne 0) {
    exit $uvExitCode
}

Write-Output 'Next: specle init <target-directory>'
