param([Parameter(Mandatory)][ValidatePattern('^[a-f0-9]{64}$')][string]$Sha256)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$lock = Join-Path $project 'configs/diversity_w3_supplement.json'
if ((Get-FileHash -LiteralPath $lock).Hash -ne $Sha256) { throw 'Wrong synthetic supplement' }
$spec = Get-Content -Raw -LiteralPath $lock | ConvertFrom-Json
foreach ($entry in $spec.files.psobject.Properties) {
    if ((Get-FileHash -LiteralPath (Join-Path $project $entry.Name)).Hash -ne $entry.Value) { throw 'Source drift' }
}
$ubuntu = @(Get-ChildItem HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss | Get-ItemProperty | Where-Object DistributionName -eq 'Ubuntu')
if ($ubuntu.Count -ne 1) { throw 'Ubuntu registration ambiguous' }
$vhd = Get-Item -LiteralPath (Join-Path $ubuntu[0].BasePath 'ext4.vhdx')
$volume = Get-Volume -FilePath $vhd.FullName
if (!$volume.DriveLetter -or $volume.SizeRemaining -lt 8GB) { throw 'Insufficient host headroom' }
$drive = $volume.DriveLetter.ToString().ToLowerInvariant()
Write-Output "Host $drive free bytes $($volume.SizeRemaining)"
wsl.exe -d Ubuntu --cd $project env OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 ARROW_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 W3_HOST_DRIVE=$drive W3_HOST_FREE=$($volume.SizeRemaining) W3_SYNTHETIC_SHA=$Sha256 .venv/bin/python -B -m unittest -v experiments.diversity_w3_final.test_preflight experiments.diversity_w3.test_checks
if ($LASTEXITCODE -ne 0) { throw 'Synthetic preflight failed' }
