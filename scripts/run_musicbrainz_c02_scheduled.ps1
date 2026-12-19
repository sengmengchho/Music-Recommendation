# One-time Windows Task Scheduler launcher. Only allow the scheduled local second.
$ErrorActionPreference = 'Stop'
$start = [DateTimeOffset]::ParseExact('2026-12-13T08:43:42+07:00', "yyyy-MM-dd'T'HH:mm:sszzz",
    [Globalization.CultureInfo]::InvariantCulture)
$now = [DateTimeOffset]::Now
$zone = Get-TimeZone
if ($zone.Id -ne 'SE Asia Standard Time' -or $now.Offset -ne [TimeSpan]::FromHours(7) -or
    $now -lt $start -or $now -ge $start.AddSeconds(1)) {
    Write-Error 'C02 missed the scheduled Windows launch second or timezone check.'
    exit 1
}

try {
    $project = Split-Path -Parent $PSScriptRoot
    Set-Location -LiteralPath $project
    $bootstrap = Join-Path $PSScriptRoot 'run_musicbrainz_c02_scheduled.py'
    $expected = '1c1aa894290b52646079ab94bb5be87d07b2731957a4011f525ef5fa9288ea13'
    if ((Get-FileHash -LiteralPath $bootstrap -Algorithm SHA256).Hash -ne $expected) {
        throw 'WSL bootstrap fingerprint changed.'
    }

    $ubuntu = @(Get-ChildItem HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss |
        ForEach-Object { Get-ItemProperty -LiteralPath $_.PSPath } |
        Where-Object { $_.DistributionName -eq 'Ubuntu' })
    if ($ubuntu.Count -ne 1) { throw 'Ubuntu distro registry lookup failed.' }
    $base = $ubuntu[0].BasePath
    $extendedPrefix = [string][char]92 + [char]92 + '?' + [char]92
    if ($base.StartsWith($extendedPrefix)) { $base = $base.Substring(4) }
    $drive = [IO.Path]::GetPathRoot($base)
    if ($drive.Length -ne 3 -or $drive[1] -ne ':' -or $drive[2] -ne [char]92 -or
        (Get-PSDrive -Name ($drive.Substring(0,1))).Free -lt 4GB) {
        throw 'Ubuntu host volume lacks verified free space.'
    }

    $wsl = Join-Path $env:SystemRoot 'System32\wsl.exe'
    & $wsl -d Ubuntu --cd '/mnt/d/I5/Advanced_Programming_for_Data_Science/music_recommendation' `
        .venv/bin/python -B scripts/run_musicbrainz_c02_scheduled.py --scheduled --windows-start-utc ($now.ToUniversalTime().ToString('o'))
    exit $LASTEXITCODE
} catch {
    Write-Error 'C02 Windows launch preflight failed. No continuation is authorized.'
    exit 1
}
