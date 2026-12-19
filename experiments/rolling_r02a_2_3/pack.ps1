# Temporary transport of public dependencies only. Native tar is read by WSL.
function Write-RuntimeArchive([string]$Destination) {
    $deps = (Resolve-Path .venv/lib/python3.12/site-packages).Path
    $dir = [IO.DirectoryInfo]::new($deps)
    while ($dir.FullName -ne (Get-Location).Path) {
        if ($null -eq $dir -or $dir.Attributes.HasFlag([IO.FileAttributes]::ReparsePoint)) {throw 'Redirected runtime'}
        $dir=$dir.Parent
    }
    $options = [IO.EnumerationOptions]::new()
    $options.RecurseSubdirectories=$true
    $options.IgnoreInaccessible=$false
    $options.AttributesToSkip=0
    $stream=[IO.File]::Open($Destination,'CreateNew','Write','None')
    try {
        $writer=[System.Formats.Tar.TarWriter]::new($stream)
        try {
            foreach ($item in [IO.DirectoryInfo]::new($deps).EnumerateFileSystemInfos('*',$options)) {
                if ($item.Attributes.HasFlag([IO.FileAttributes]::ReparsePoint)) {throw 'Runtime link'}
                if ($item -is [IO.DirectoryInfo]) {continue}
                $name=$item.FullName.Substring($deps.Length+1).Replace('\','/')
                if ($name -match '(^|/)(tests|__pycache__)(/|$)|\.(pyc|parquet)$') {continue}
                $writer.WriteEntry($item.FullName,$name)
            }
        } finally {$writer.Dispose()}
    } finally {$stream.Dispose()}
}
