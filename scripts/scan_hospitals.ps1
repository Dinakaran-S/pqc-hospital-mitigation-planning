param(
    [string]$Plan = "data/scan_plan_2026-12.csv",
    [string]$OutDir = "data/raw",
    [int]$PauseSeconds = 30,
    [string]$Suffix = "",
    [switch]$DryRun,
    [switch]$Force
)
$ErrorActionPreference = "Stop"
if (-not (Test-Path $Plan)) { throw "Plan file not found: $Plan" }
if (-not (Test-Path "scripts/check_scan.py")) { throw "scripts/check_scan.py missing" }
if (-not (Get-Command sslyze -ErrorAction SilentlyContinue)) { throw "sslyze not on PATH. Activate .venv first." }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

function Check-Scan($path) {
    $line = (& python scripts/check_scan.py $path) | Select-Object -First 1
    $p = $line -split '\|'
    return [pscustomobject]@{ status = $p[0]; scan_status = $p[1]; ip = $p[2]; tls13 = $p[3]; groups = $p[4] }
}

$runStamp = (Get-Date).ToUniversalTime().ToString("yyyyMMdd_HHmmss") + "Z"
$logPath = "data/scan_log_$runStamp.csv"
$rows = Import-Csv $Plan
$log = New-Object System.Collections.Generic.List[object]

foreach ($r in $rows) {
    $label = $r.label + $Suffix
    $existing = Get-ChildItem -Path $OutDir -Filter ("*_{0}.json" -f $label) -ErrorAction SilentlyContinue |
                Sort-Object Name | Select-Object -Last 1
    if ($existing -and -not $Force) {
        $c = Check-Scan $existing.FullName
        if ($c.status -eq "OK") {
            Write-Host ("[skip] {0} already scanned: {1}" -f $r.hostname, $existing.Name)
            $log.Add([pscustomobject]@{ run = $runStamp; label = $label; hostname = $r.hostname; group = $r.group
                region = $r.region; started_utc = ""; seconds = 0; status = "OK(existing)"
                scan_status = $c.scan_status; ip = $c.ip; tls13 = $c.tls13; groups = $c.groups; file = $existing.FullName })
            continue
        }
    }
    $stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMdd_HHmmss") + "Z"
    $file = Join-Path $OutDir ("{0}_{1}.json" -f $stamp, $label)
    $target = "{0}:443" -f $r.hostname
    Write-Host ("[{0}] {1}" -f $stamp, $target)
    if ($DryRun) { continue }

    $t0 = Get-Date
    $c = [pscustomobject]@{ status = "NO_OUTPUT"; scan_status = ""; ip = ""; tls13 = ""; groups = "" }
    try {
        & sslyze --json_out=$file --slow_connection --tls_config disable `
            --certinfo --sslv2 --sslv3 --tlsv1 --tlsv1_1 --tlsv1_2 --tlsv1_3 --supported_groups `
            --quiet $target | Out-Null
        if (Test-Path $file) { $c = Check-Scan $file }
    } catch { $c.status = "ERROR: " + $_.Exception.Message }

    $log.Add([pscustomobject]@{ run = $runStamp; label = $label; hostname = $r.hostname; group = $r.group
        region = $r.region; started_utc = $t0.ToUniversalTime().ToString("s") + "Z"
        seconds = [int]((Get-Date) - $t0).TotalSeconds; status = $c.status
        scan_status = $c.scan_status; ip = $c.ip; tls13 = $c.tls13; groups = $c.groups; file = $file })
    $log | Export-Csv -NoTypeInformation -Path $logPath
    Start-Sleep -Seconds $PauseSeconds
}
if (-not $DryRun) { $log | Export-Csv -NoTypeInformation -Path $logPath; Write-Host "Log: $logPath" }
