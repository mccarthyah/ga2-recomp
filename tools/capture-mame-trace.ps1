param([string]$MameDir)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if (-not $MameDir) {
    foreach ($folder in @('mame', 'name')) {
        $candidate = Join-Path $root $folder
        if (Test-Path (Join-Path $candidate 'mame.exe') -PathType Leaf) {
            $MameDir = $candidate
            break
        }
    }
}
if (-not $MameDir) { throw 'No mame.exe found. Pass -MameDir with the folder containing it.' }
$MameDir = (Resolve-Path -LiteralPath $MameDir).Path
$exe = Join-Path $MameDir 'mame.exe'
if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw "Not found: $exe" }
$romDir = $MameDir
if (-not (Test-Path (Join-Path $romDir 'ga2.zip') -PathType Leaf)) { $romDir = $root }
if (-not (Test-Path (Join-Path $romDir 'ga2.zip') -PathType Leaf)) {
    throw 'ga2.zip was not found beside mame.exe or at the repository root.'
}

$output = Join-Path $root 'build/mame-reference'
New-Item -ItemType Directory -Force -Path $output | Out-Null
$commands = Join-Path $output 'capture.cmd.txt'
@(
    'focus :mainpcb:maincpu'
    'trace ga2-v60-reset.log,:mainpcb:maincpu'
    'bpset 1330ec,1,{trace off,:mainpcb:maincpu}'
    'go'
) | Set-Content -LiteralPath $commands -Encoding ASCII

Push-Location $output
try {
    Write-Host 'MAME should pause at V60 PC 001330EC. Close MAME once it stops.'
    Write-Host "Trace output: $(Join-Path $output 'ga2-v60-reset.log')"
    & $exe -rompath $romDir -debug -debugscript $commands ga2
    if ($LASTEXITCODE -ne 0) { throw "MAME exited with code $LASTEXITCODE" }
} finally {
    Pop-Location
}
