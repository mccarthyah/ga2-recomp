param(
    [string]$Eeprom = 'build/ga2-settings.bin.txt',
    [string]$ListenAddress = '127.0.0.1',
    [ValidateRange(1, 65535)][int]$Port = 8765,
    [switch]$Test
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $Root
try {
    if (-not (Test-Path -LiteralPath $Eeprom -PathType Leaf) -or (Get-Item -LiteralPath $Eeprom).Length -ne 128) {
        throw "Expected an initialized 128-byte EEPROM file at '$Eeprom'."
    }
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $Python = & py -3 -c 'import sys; print(sys.executable)'
    } else {
        $Python = & python -c 'import sys; print(sys.executable)'
    }
    if ($LASTEXITCODE -ne 0 -or -not $Python) { throw 'Install Python 3.10 or newer for Windows.' }

    & cmake -S . -B build/cmake-win "-DPython3_EXECUTABLE=$Python" -DCMAKE_BUILD_TYPE=Release
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & cmake --build build/cmake-win --config Release --parallel
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & cmake --build build/cmake-win --config Release --target ga2_prep
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    if ($Test) {
        & ctest --test-dir build/cmake-win -C Release --output-on-failure
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & $Python tools/check_native_play.py $Eeprom
    } else {
        & $Python tools/play_ga2.py $Eeprom --host $ListenAddress --port $Port
    }
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
