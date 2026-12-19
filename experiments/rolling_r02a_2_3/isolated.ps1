param([Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{64}$')][string]$Sha256,
      [ValidateSet('verify','check','suite','fault','tamper','recover')][string]$Mode='verify',[string]$RunId='')
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$manifest = Join-Path $PSScriptRoot 'remediation.sha256'
if ((Get-FileHash $manifest).Hash -ne $Sha256) { throw 'Remediation digest mismatch' }
$pin = @(Get-Content $manifest | Where-Object { $_.EndsWith('  experiments/rolling_r02a_2_3/isolate.sh') })
if ($pin.Count -ne 1 -or (Get-FileHash (Join-Path $PSScriptRoot 'isolate.sh')).Hash -ne $pin[0].Substring(0,64)) { throw 'Launcher mismatch' }
if ($Mode -eq 'recover') {
    if ($RunId -cnotmatch '^[a-f0-9]{32}$') {throw 'Exact synthetic run ID required'}
} else {
    if ($RunId) {throw 'Fresh runs cannot reuse IDs'}
    $RunId=[guid]::NewGuid().ToString('N')
}
$pin=@(Get-Content $manifest | Where-Object { $_.EndsWith('  experiments/rolling_r02a_2_3/pack.ps1') })
if ($pin.Count -ne 1 -or (Get-FileHash (Join-Path $PSScriptRoot 'pack.ps1')).Hash -ne $pin[0].Substring(0,64)) {throw 'Packer mismatch'}
if ((Get-Location).Path -ne $root) {throw 'Run from project root'}
. (Join-Path $PSScriptRoot 'pack.ps1')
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
    wsl.exe -d Ubuntu --cd $root --exec /usr/bin/env -i PATH=/usr/bin:/bin R02_EMPTY=$mount "R02_TAR=$mount.tar" /bin/bash --noprofile --norc experiments/rolling_r02a_2_3/isolate.sh $Sha256 $drive $volume.SizeRemaining $Mode $RunId
    if ($LASTEXITCODE -ne 0) { throw "Isolation stopped ($LASTEXITCODE)" }
} finally {
    if ($Mode -ne 'recover') { [IO.File]::Delete("$empty.tar") }
    [IO.Directory]::Delete($empty,$false)
}
