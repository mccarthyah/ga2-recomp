param(
    [string]$MameDir,
    [ValidatePattern('^[0-9a-fA-F]{1,6}$')]
    [string]$StopPc = '1330ec',
    [switch]$Batch,
    [ValidatePattern('^[0-9a-fA-F]{1,6}$')]
    [string[]]$Checkpoint = @(),
    [switch]$Trace,
    [ValidateRange(1, 300)]
    [int]$EmulatedSeconds = 15,
    [ValidateRange(5, 600)]
    [int]$TimeoutSeconds = 90
)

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
if ($Batch) {
    # Stay in the same working directory as interactive captures so the same
    # MAME NVRAM is available. Fresh per-run artifacts prevent stale successes.
    $pcs = @((@($Checkpoint) + @($StopPc)) | ForEach-Object { $_.ToLowerInvariant().PadLeft(6, '0') })
    if (@($pcs | Select-Object -Unique).Count -ne $pcs.Count) {
        throw 'Each checkpoint must be distinct, including -StopPc.'
    }
    $runName = 'batch-' + [guid]::NewGuid().ToString('N')
    $runDir = Join-Path $output $runName
    New-Item -ItemType Directory -Path $runDir | Out-Null
    $commands = Join-Path $runDir 'capture.cmd.txt'
    $scriptLines = @('focus :mainpcb:maincpu')
    if ($Trace) { $scriptLines += "trace $runName/ga2-v60.log,:mainpcb:maincpu" }
    for ($i = 0; $i -lt $pcs.Count; $i++) {
        $pc = $pcs[$i]
        # Only the breakpoint action can create this one-byte marker.
        $action = "save $runName/hit-$pc.bin,$pc,1"
        if ($i -eq $pcs.Count - 1) {
            if ($Trace) { $action += '; trace off,:mainpcb:maincpu' }
            $action += '; quit'
        }
        $scriptLines += "bpset $pc,1,{$action}"
    }
    $scriptLines += 'go'
    $scriptLines | Set-Content -LiteralPath $commands -Encoding ASCII
    $mameArgs = @('-rompath', ('"' + $romDir + '"'), '-debug', '-debugger', 'none',
        '-debugscript', ('"' + $commands + '"'), '-skip_gameinfo', '-video', 'none',
        '-sound', 'none', '-nothrottle', '-seconds_to_run', $EmulatedSeconds, 'ga2')
    $proc = Start-Process -FilePath $exe -ArgumentList $mameArgs -WorkingDirectory $output `
        -RedirectStandardOutput (Join-Path $runDir 'mame.stdout.txt') `
        -RedirectStandardError (Join-Path $runDir 'mame.stderr.txt') -PassThru
    $timedOut = -not $proc.WaitForExit($TimeoutSeconds * 1000)
    if ($timedOut) {
        Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
        $proc.WaitForExit()
    }
    $missing = @()
    foreach ($pc in $pcs) {
        $marker = Get-Item -LiteralPath (Join-Path $runDir "hit-$pc.bin") -ErrorAction SilentlyContinue
        if ($null -ne $marker -and $marker.Length -eq 1) { Write-Host "HIT     0x$pc" }
        else { Write-Host "NOT HIT 0x$pc"; $missing += $pc }
    }
    Write-Host "Artifacts: $runDir"
    if ($timedOut) { throw "MAME exceeded the $TimeoutSeconds-second wall-clock timeout." }
    if ($proc.ExitCode -ne 0) { throw "MAME exited with code $($proc.ExitCode). See mame.stderr.txt." }
    if ($missing.Count) { throw 'Not all checkpoints were reached before MAME exited.' }
    return
}
if ($Checkpoint.Count -or $Trace) { throw '-Checkpoint and -Trace require -Batch.' }

$commands = Join-Path $output 'capture.cmd.txt'
$traceName = if ($StopPc -eq '1330ec') { 'ga2-v60-reset.log' } else { "ga2-v60-$StopPc.log" }
@(
    'focus :mainpcb:maincpu'
    "trace ${traceName},:mainpcb:maincpu"
    "bpset $StopPc,1,{trace off,:mainpcb:maincpu}"
    'go'
) | Set-Content -LiteralPath $commands -Encoding ASCII

Push-Location $output
try {
    Write-Host "MAME should pause at V60 PC $StopPc. Close it after collecting any debugger readings."
    Write-Host "Trace output: $(Join-Path $output $traceName)"
    & $exe -rompath $romDir -debug -debugscript $commands ga2
    if ($LASTEXITCODE -ne 0) { throw "MAME exited with code $LASTEXITCODE" }
} finally {
    Pop-Location
}
