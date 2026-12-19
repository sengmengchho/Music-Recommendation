param([Parameter(Mandatory)][ValidatePattern('^[a-f0-9]{64}$')][string]$Sha256)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$lock = Join-Path $PSScriptRoot 'execution_manifest.json'
if ((Get-FileHash -LiteralPath $lock).Hash -ne $Sha256) { throw 'Execution manifest drift' }
$ubuntu = @(Get-ChildItem HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss | Get-ItemProperty | Where-Object DistributionName -eq 'Ubuntu')
if ($ubuntu.Count -ne 1) { throw 'Ubuntu registration ambiguous' }
$volume = Get-Volume -FilePath (Join-Path $ubuntu[0].BasePath 'ext4.vhdx')
if (!$volume.DriveLetter -or $volume.SizeRemaining -lt 8GB) { throw 'Insufficient host headroom' }
$drive = $volume.DriveLetter.ToString().ToLowerInvariant()
wsl.exe -d Ubuntu --cd $project env R02_HOST=$drive R02_FREE=$($volume.SizeRemaining) .venv/bin/python -I -B experiments/rolling_r02a/runner.py --synthetic $Sha256
if ($LASTEXITCODE -ne 0) {throw 'R02-A synthetic checks stopped'}
