param([Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{64}$')][string]$Sha256)
$Mode='diagnostics'
$clock=[Diagnostics.Stopwatch]::StartNew()
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$manifest = Join-Path $PSScriptRoot 'launch.sha256'
if ((Get-FileHash $manifest).Hash -ne $Sha256) { throw 'Remediation digest mismatch' }
$pin = @(Get-Content $manifest | Where-Object { $_.EndsWith('  experiments/rolling_r02a_2_4/isolate.sh') })
if ($pin.Count -ne 1 -or (Get-FileHash (Join-Path $PSScriptRoot 'isolate.sh')).Hash -ne $pin[0].Substring(0,64)) { throw 'Launcher mismatch' }
$RunId=[guid]::NewGuid().ToString("N")
$pin=@(Get-Content $manifest | Where-Object { $_.EndsWith('  experiments/rolling_r02a_2_3/pack.ps1') })
if ($pin.Count -ne 1 -or (Get-FileHash (Join-Path $root 'experiments/rolling_r02a_2_3/pack.ps1')).Hash -ne $pin[0].Substring(0,64)) {throw 'Packer mismatch'}
if ((Get-Location).Path -ne $root) {throw 'Run from project root'}
. (Join-Path $root 'experiments/rolling_r02a_2_3/pack.ps1')
$ubuntu = @(Get-ChildItem HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss | Get-ItemProperty | Where-Object DistributionName -eq 'Ubuntu')
if ($ubuntu.Count -ne 1) { throw 'Ubuntu registration ambiguous' }
$volume = Get-Volume -FilePath (Join-Path $ubuntu[0].BasePath 'ext4.vhdx')
if (!$volume.DriveLetter -or $volume.SizeRemaining -lt 8GB) { throw 'Insufficient host headroom' }
$drive = $volume.DriveLetter.ToString().ToLowerInvariant()
$empty = Join-Path ([IO.Path]::GetTempPath()) ('r023-' + [guid]::NewGuid().ToString('N'))
if ($empty.Substring(0,2) -ne ($drive + ':')) { throw 'Host volume mismatch' }
$mount = '/mnt/' + $drive + $empty.Substring(2).Replace('\','/')
$null = New-Item -ItemType Directory -Path $empty
try {
    if ($Mode -ne 'recover') { Write-RuntimeArchive "$empty.tar" }
    $budget=840-[int][Math]::Ceiling($clock.Elapsed.TotalSeconds)
    if ($budget -lt 120) {throw 'Insufficient time'}
    wsl.exe -d Ubuntu --cd $root --exec /usr/bin/env -i PATH=/usr/bin:/bin R02_EMPTY=$mount "R02_TAR=$mount.tar" /usr/bin/timeout -k 5 $budget /bin/bash --noprofile --norc experiments/rolling_r02a_2_4/isolate.sh $Sha256 $drive $volume.SizeRemaining $Mode $RunId
    if ($LASTEXITCODE -ne 0) { throw "Isolation stopped ($LASTEXITCODE)" }
} finally {
    if ($Mode -ne 'recover') { [IO.File]::Delete("$empty.tar") }
    [IO.Directory]::Delete($empty,$false)
}
