param(
    [string]$Plan = "data/scan_plan_2026-12.csv",
    [string]$OutDir = "data/raw",
    [int]$PauseSeconds = 30,
    [string]$Suffix = "",
    [switch]$DryRun
)
$ErrorActionPreference = "Stop"
if (-not (Test-Path $Plan)) { throw "Plan file not found: $Plan" }
if (-not (Get-Command sslyze -ErrorAction SilentlyContinue)) { throw "sslyze not on PATH. Activate .venv first." }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$runStamp = (Get-Date).ToUniversalTime().ToString("yyyyMMdd_HHmmss") + "Z"
$logPath = "data/scan_log_$runStamp.csv"
$rows = Import-Csv $Plan
$log = New-Object System.Collections.Generic.List[object]

foreach ($r in $rows) {
    $stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMdd_HHmmss") + "Z"
    $file = Join-Path $OutDir ("{0}_{1}{2}.json" -f $stamp, $r.label, $Suffix)
    $target = "{0}:443" -f $r.hostname
    Write-Host ("[{0}] {1}" -f $stamp, $target)
    if ($DryRun) { continue }

    $t0 = Get-Date
    $status = "NO_OUTPUT"; $scanStatus = ""; $ip = ""
    try {
        & sslyze --json_out=$file --slow_connection --tls_config disable `
            --certinfo --sslv2 --sslv3 --tlsv1 --tlsv1_1 --tlsv1_2 --tlsv1_3 --supported_groups `
            --quiet $target | Out-Null
        if (Test-Path $file) {
            $j = Get-Content $file -Raw | ConvertFrom-Json
            if ($j.invalid_server_strings.Count -gt 0) { $status = "INVALID_TARGET" }
            elseif ($j.server_scan_results.Count -gt 0) {
                $scanStatus = $j.server_scan_results[0].scan_status
                $ip = $j.server_scan_results[0].server_location.ip_address
                $status = "OK"
            }
        }
    } catch { $status = "ERROR: " + $_.Exception.Message }

    $log.Add([pscustomobject]@{
        run = $runStamp; label = $r.label + $Suffix; hostname = $r.hostname; group = $r.group
        region = $r.region; started_utc = $t0.ToUniversalTime().ToString("s") + "Z"
        seconds = [int]((Get-Date) - $t0).TotalSeconds; status = $status
        scan_status = $scanStatus; ip = $ip; file = $file
    })
    $log | Export-Csv -NoTypeInformation -Path $logPath
    Start-Sleep -Seconds $PauseSeconds
}
if (-not $DryRun) { Write-Host "Log: $logPath" }
