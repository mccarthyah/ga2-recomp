param(
    [string]$MameDir,
    [ValidatePattern('^[0-9a-fA-F]{1,6}$')]
    [string]$StopPc = '1330ec',
    [switch]$Batch,
    [switch]$Latest,
    [ValidatePattern('^[0-9a-fA-F]{1,6}$')]
    [string[]]$Checkpoint = @(),
    [switch]$Trace,
    [ValidatePattern('^[0-9a-fA-F]{1,6}$')]
    [string]$TraceFromPc,
    [switch]$TraceV25,
    [ValidateRange(1, 300)]
    [int]$EmulatedSeconds = 15,
    [ValidateRange(5, 600)]
    [int]$TimeoutSeconds = 90
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$capture = $null
if ($Latest) {
    if ($PSBoundParameters.ContainsKey('StopPc') -or $PSBoundParameters.ContainsKey('Checkpoint')) {
        throw '-Latest selects checkpoints automatically; do not combine it with -StopPc or -Checkpoint.'
    }
    $plan = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'boot_checkpoints.json') -Raw | ConvertFrom-Json
    if ($plan.set -ne 'ga2' -or $plan.candidate -notmatch '^[0-9a-fA-F]{1,6}$') {
        throw 'Invalid ga2 checkpoint plan.'
    }
    $StopPc = [string]$plan.candidate
    $Checkpoint = @($plan.confirmed)
    foreach ($pc in $Checkpoint) {
        if ($pc -notmatch '^[0-9a-fA-F]{1,6}$') { throw 'Invalid confirmed checkpoint in plan.' }
    }
    $capture = $plan.capture
    if ($null -ne $capture -and ($capture.address -notmatch '^[0-9a-fA-F]{1,6}$' -or
        $capture.length -notmatch '^[0-9a-fA-F]{1,4}$' -or $capture.filename -notmatch '^[a-zA-Z0-9_-]+[.]bin[.]txt$')) {
        throw 'Invalid memory capture in checkpoint plan.'
    }
    $Batch = $true
    Write-Host "Checking the latest native boot checkpoint: 0x$StopPc"
}
if ($TraceFromPc) {
    $TraceFromPc = $TraceFromPc.ToLowerInvariant().PadLeft(6, '0')
    $starts = @($Checkpoint | ForEach-Object { $_.ToLowerInvariant().PadLeft(6, '0') })
    if (-not $Batch -or -not $Trace -or $TraceFromPc -notin $starts) {
        throw '-TraceFromPc requires batch tracing and must name an intermediate checkpoint.'
    }
}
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
    if ($pcs.Count -gt 65) { throw 'At most 64 intermediate checkpoints are supported.' }
    $runName = 'batch-' + [guid]::NewGuid().ToString('N')
    $runDir = Join-Path $output $runName
    New-Item -ItemType Directory -Path $runDir | Out-Null
    $commands = Join-Path $runDir 'capture.cmd.txt'
    $scriptLines = @('focus :mainpcb:maincpu', "save $runName/script-started.bin,fffff0,1")
    $traceCommand = "trace $runName/ga2-v60.log.txt,:mainpcb:maincpu"
    if ($Trace -and -not $TraceFromPc) { $scriptLines += $traceCommand }
    if ($TraceV25) {
        # focus ignores the other CPUs. Re-enable V25 hooks without changing
        # the visible CPU used for the V60 breakpoints.
        $scriptLines += 'observe :mainpcb:mcu'
        $scriptLines += "trace $runName/ga2-v25.log.txt,:mainpcb:mcu"
    }
    # Stamp intermediate checkpoints once, even when they sit in hot loops.
    # temp0 is reserved for the focused trace's start/stop gate.
    $scriptLines += @('do temp1=0', 'do temp2=0')
    for ($i = 0; $i -lt $pcs.Count; $i++) {
        $pc = $pcs[$i]
        # Only the breakpoint action can create this one-byte marker.
        $action = "save $runName/hit-$pc.bin,$pc,1"
        if ($i -eq $pcs.Count - 1) {
            if ($null -ne $capture) {
                $action += "; save $runName/$($capture.filename),$($capture.address),$($capture.length)"
            }
            if ($Trace) { $action += '; trace off,:mainpcb:maincpu' }
            if ($TraceV25) { $action += '; trace off,:mainpcb:mcu' }
            $action += '; quit'
        } else {
            $action += '; go'
        }
        if ($pc -eq $TraceFromPc) {
            $scriptLines += 'do temp0=0'
            $scriptLines += "bpset $pc,!temp0,{do temp0=1; $traceCommand; $action}"
        } elseif ($TraceFromPc -and $i -eq $pcs.Count - 1) {
            # Ignore early hits of the stop PC before tracing has started.
            $scriptLines += "bpset $pc,temp0,{$action}"
        } elseif ($i -lt $pcs.Count - 1) {
            $register = if ($i -lt 32) { 'temp1' } else { 'temp2' }
            $bit = (1L -shl ($i % 32)).ToString('x')
            $scriptLines += "bpset $pc,!($register&$bit),{do $register=$register|$bit; $action}"
        } else {
            $scriptLines += "bpset $pc,1,{$action}"
        }
    }
    $scriptLines += 'go'
    $scriptLines | Set-Content -LiteralPath $commands -Encoding ASCII
    $mameArgs = @('-rompath', ('"' + $romDir + '"'), '-debug', '-debugger', 'windows',
        '-debugscript', ('"' + $commands + '"'), '-skip_gameinfo',
        '-sound', 'none', '-nothrottle', '-seconds_to_run', $EmulatedSeconds, 'ga2')
    $proc = Start-Process -FilePath $exe -ArgumentList $mameArgs -WorkingDirectory $output `
        -RedirectStandardOutput (Join-Path $runDir 'mame.stdout.txt') `
        -RedirectStandardError (Join-Path $runDir 'mame.stderr.txt') -PassThru
    # Windows PowerShell can lose ExitCode after the process exits unless
    # the Process object has acquired and retained a native handle.
    try { $null = $proc.Handle } catch { Write-Verbose 'MAME exited before its handle could be retained.' }
    $timedOut = -not $proc.WaitForExit($TimeoutSeconds * 1000)
    if ($timedOut) {
        Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
        $proc.WaitForExit()
    }
    $exitCode = $proc.ExitCode
    $started = Test-Path -LiteralPath (Join-Path $runDir 'script-started.bin') -PathType Leaf
    if ($started) { Write-Host 'MAME debugger script started.' }
    else { Write-Host 'MAME debugger script did not create its startup marker.' }
    $missing = @()
    $results = @()
    foreach ($pc in $pcs) {
        $marker = Get-Item -LiteralPath (Join-Path $runDir "hit-$pc.bin") -ErrorAction SilentlyContinue
        $hit = $null -ne $marker -and $marker.Length -eq 1
        $results += [ordered]@{ pc = $pc; hit = $hit }
        if ($hit) { Write-Host "HIT     0x$pc" }
        else { Write-Host "NOT HIT 0x$pc"; $missing += $pc }
    }
    $captureOk = $null
    if ($null -ne $capture) {
        $file = Get-Item -LiteralPath (Join-Path $runDir $capture.filename) -ErrorAction SilentlyContinue
        $captureOk = $null -ne $file -and $file.Length -eq [Convert]::ToInt32($capture.length, 16)
        if ($captureOk) { Write-Host "Captured: $($capture.filename) ($($file.Length) bytes)" }
    }
    $v60TraceOk = $null
    if ($Trace) {
        $log = Get-Item -LiteralPath (Join-Path $runDir 'ga2-v60.log.txt') -ErrorAction SilentlyContinue
        $v60TraceOk = $null -ne $log -and $log.Length -gt 0
        if ($v60TraceOk) { Write-Host "Captured: ga2-v60.log.txt ($($log.Length) bytes)" }
    }
    $v25TraceOk = $null
    if ($TraceV25) {
        $log = Get-Item -LiteralPath (Join-Path $runDir 'ga2-v25.log.txt') -ErrorAction SilentlyContinue
        $v25TraceOk = $null -ne $log -and $log.Length -gt 0
        if ($v25TraceOk) { Write-Host "Captured: ga2-v25.log.txt ($($log.Length) bytes)" }
    }
    [ordered]@{
        set = 'ga2'
        stop_pc = $pcs[-1]
        script_started = $started
        timed_out = $timedOut
        exit_code = $exitCode
        checkpoints = $results
        capture = $capture
        capture_ok = $captureOk
        v60_trace_ok = $v60TraceOk
        v25_trace_ok = $v25TraceOk
    } | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $runDir 'result.json') -Encoding ASCII
    Write-Host "Artifacts: $runDir"
    if ($timedOut) { throw "MAME exceeded the $TimeoutSeconds-second wall-clock timeout." }
    if (($null -ne $exitCode -and $exitCode -ne 0) -or -not $started -or $missing.Count) {
        $stderrPath = Join-Path $runDir 'mame.stderr.txt'
        if (Test-Path -LiteralPath $stderrPath) {
            Get-Content -LiteralPath $stderrPath -Tail 12 | ForEach-Object { Write-Host $_ }
        }
        if ($null -ne $exitCode -and $exitCode -ne 0) {
            throw "MAME exited with code $exitCode. See mame.stderr.txt in the artifacts folder."
        }
        if (-not $started) { throw 'The MAME debugger script did not start. See the artifacts folder.' }
        throw 'Not all checkpoints were reached before MAME exited. See the NOT HIT lines above.'
    }
    if ($captureOk -eq $false) { throw "Expected memory capture $($capture.filename) was not saved." }
    if ($v60TraceOk -eq $false) { throw 'Expected a nonempty V60 instruction trace.' }
    if ($v25TraceOk -eq $false) { throw 'Expected a nonempty V25 instruction trace.' }
    if ($null -eq $exitCode) {
        Write-Warning 'Windows did not report an exit code; all breakpoint markers were verified.'
    }
    return
}
if ($Checkpoint.Count -or $Trace -or $TraceV25) { throw '-Checkpoint, -Trace, and -TraceV25 require -Batch or -Latest.' }

$commands = Join-Path $output 'capture.cmd.txt'
$traceName = if ($StopPc -eq '1330ec') { 'ga2-v60-reset.log.txt' } else { "ga2-v60-$StopPc.log.txt" }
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
