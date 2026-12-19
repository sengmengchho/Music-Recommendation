param([Parameter(Mandatory)][string]$ManifestSha, [switch]$Live)
$ErrorActionPreference = 'Stop'
$ubuntu = @(Get-ChildItem HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss | Get-ItemProperty | Where-Object DistributionName -eq 'Ubuntu')
if ($ubuntu.Count -ne 1) { throw 'Ambiguous Ubuntu registration' }
$vhd = Get-Item -LiteralPath (Join-Path $ubuntu[0].BasePath 'ext4.vhdx')
$volume = Get-Volume -FilePath $vhd.FullName
if (!$volume.DriveLetter -or $volume.SizeRemaining -lt 8GB) { throw 'Hosting volume unavailable or below 8 GiB' }
$drive = $volume.DriveLetter.ToString().ToLowerInvariant()
$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$flags = @('--manifest-sha', $ManifestSha, '--host-drive', $drive, '--host-free', $volume.SizeRemaining)
if ($Live) { $flags += '--live' }
wsl.exe -d Ubuntu --cd $project env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -B -m experiments.discovery_e01.runner @flags
if ($LASTEXITCODE -ne 0) { throw 'D02 stopped' }
