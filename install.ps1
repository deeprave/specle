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
    $uvPath = $uvCommand.Source
} else {
    Write-Output 'Installing uv through Astral.'
    $previousNoModifyPath = $env:UV_NO_MODIFY_PATH
    $env:UV_NO_MODIFY_PATH = '1'
    try {
        irm https://astral.sh/uv/install.ps1 | iex
    } finally {
        if ($null -eq $previousNoModifyPath) {
            Remove-Item Env:UV_NO_MODIFY_PATH -ErrorAction SilentlyContinue
        } else {
            $env:UV_NO_MODIFY_PATH = $previousNoModifyPath
        }
    }

    $uvInstallDirectory = if ($env:UV_INSTALL_DIR) {
        $env:UV_INSTALL_DIR
    } else {
        Join-Path $HOME '.local/bin'
    }
    $uvPath = @(
        (Join-Path $uvInstallDirectory 'uv.exe'),
        (Join-Path $uvInstallDirectory 'uv.cmd')
    ) | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } |
        Select-Object -First 1
    if ($null -eq $uvPath) {
        [Console]::Error.WriteLine(
            "Astral installed uv, but no executable was found in $uvInstallDirectory."
        )
        exit 1
    }
}

$savedErrorActionPreference = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
& $uvPath tool install specle
$uvExitCode = $LASTEXITCODE
$ErrorActionPreference = $savedErrorActionPreference
if ($uvExitCode -ne 0) {
    exit $uvExitCode
}

$savedErrorActionPreference = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
$toolBin = & $uvPath tool dir --bin
$uvExitCode = $LASTEXITCODE
$ErrorActionPreference = $savedErrorActionPreference
if ($uvExitCode -ne 0) {
    exit $uvExitCode
}
if ($env:PATH -split [IO.Path]::PathSeparator -contains $toolBin) {
    Write-Output 'Next: specle init <target-directory>'
} else {
    $specleCommand = Join-Path $toolBin 'specle.exe'
    $escapedSpecleCommand = $specleCommand.Replace("'", "''")
    Write-Output "Next: & '$escapedSpecleCommand' init <target-directory>"
    Write-Output 'Configure PATH using your own shell policy to run specle by name.'
}
