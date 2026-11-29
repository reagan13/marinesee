$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$root = Split-Path -Parent $PSScriptRoot
$repo = Split-Path -Parent $root
$phase = Join-Path $root 'data/phase-3'
$workspace = Join-Path $root 'data/processed/phase-3'
$split = Get-Content (Join-Path $root 'data/phase-2/split.json') -Raw | ConvertFrom-Json
$training = @{}
foreach ($row in $split.photos | Where-Object split -eq train) { $training[$row.path] = $row }
$decisions = Get-Content (Join-Path $phase 'pilot-decisions.json') -Raw | ConvertFrom-Json
$destination = Join-Path $workspace 'crop-pilot'
if (Test-Path -LiteralPath $destination) { throw 'Preserve existing crop-pilot before rebuilding.' }
$originals = Join-Path $destination 'originals'
$null = New-Item -ItemType Directory -Path $destination, $originals
function Save-Image($bitmap, [string]$filename) {
    $path = Join-Path $destination $filename
    $bitmap.Save($path, [Drawing.Imaging.ImageFormat]::Png)
    $check = [Drawing.Bitmap]::new($path)
    try {
        if ($check.Width -ne $bitmap.Width -or $check.Height -ne $bitmap.Height) { throw "Invalid output $filename" }
    } finally { $check.Dispose() }
}
$rows = @(foreach ($decision in $decisions) {
    $original = $training[$decision.path]
    if (!$original) { throw "Pilot source mismatch for $($decision.id)" }
    $sourcePath = Join-Path $repo $original.path
    if ((Get-FileHash -LiteralPath $sourcePath).Hash -ne $original.sha256) { throw "Source changed: $($original.path)" }
    $originalFile = 'pilot-{0:00}-original{1}' -f $decision.id, [IO.Path]::GetExtension($sourcePath)
    Copy-Item -LiteralPath $sourcePath -Destination (Join-Path $originals $originalFile)
    if ($decision.action -ne 'crop') { continue }
    $img = [Drawing.Bitmap]::new($sourcePath)
    $crop = $null
    try {
        $stem = 'pilot-{0:00}' -f $decision.id
        $candidates = @([pscustomobject]@{bounds_percent=$decision.bounds_percent; reason=$decision.reason})
        if ($decision.alternate_crops) { $candidates += $decision.alternate_crops }
        for ($index=0; $index -lt $candidates.Count; $index++) {
            $candidate = $candidates[$index]
            $b = $candidate.bounds_percent
            $x = [int][Math]::Floor($b[0]*$img.Width/100)
            $y = [int][Math]::Floor($b[1]*$img.Height/100)
            $w = [int][Math]::Ceiling($b[2]*$img.Width/100)-$x
            $h = [int][Math]::Ceiling($b[3]*$img.Height/100)-$y
            if ($x -lt 0 -or $y -lt 0 -or $x+$w -gt $img.Width -or $y+$h -gt $img.Height -or $w -le 0 -or $h -le 0) { throw "Invalid crop for $stem" }
            $rect = [Drawing.Rectangle]::new($x,$y,$w,$h)
            $crop = $img.Clone($rect,[Drawing.Imaging.PixelFormat]::Format32bppArgb)
            $cropFile = '{0}-crop{1:00}.png' -f $stem,($index+1)
            Save-Image $crop $cropFile
            $saved = [Drawing.Bitmap]::new((Join-Path $destination $cropFile))
            try {
                foreach ($dx in @(0,($w-1))) { foreach ($dy in @(0,($h-1))) {
                    if ($saved.GetPixel($dx,$dy) -ne $img.GetPixel($x+$dx,$y+$dy)) { throw "Crop pixel mismatch $stem" }
                } }
            } finally { $saved.Dispose(); $crop.Dispose(); $crop = $null }
            [pscustomobject]@{file=$cropFile; source=$original.path; group=$original.group; species=$original.species; split='train'; kind='crop'; bounds=@($x,$y,$w,$h); decision='proposed'; reason=$candidate.reason}
        }
    } finally {
        if ($crop) { $crop.Dispose() }
        $img.Dispose()
    }
})
ConvertTo-Json -InputObject $rows -Depth 5 | Set-Content (Join-Path $destination 'manifest.json') -Encoding UTF8
$rows | Group-Object kind | Select-Object Name,Count

