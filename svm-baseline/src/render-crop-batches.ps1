$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
. (Join-Path $PSScriptRoot 'render-crop-sheet.ps1')
$root = Split-Path -Parent $PSScriptRoot
$repo = Split-Path -Parent $root
$out = Join-Path $root 'data/processed/phase-3/full-review'
$pilot = Get-Content (Join-Path (Split-Path -Parent $out) 'crop-pilot/manifest.json') -Raw | ConvertFrom-Json
$manual = Import-Csv (Join-Path $root 'data/phase-3/manual-crops.csv')
$queue = Import-Csv (Join-Path $out 'queue.csv')
foreach ($batch in $queue | Group-Object batch) {
    $folder = Join-Path $out $batch.Name
    $manifestPath = Join-Path $folder 'crops.json'
    $existing = @(if (Test-Path -LiteralPath $manifestPath) {
        foreach ($crop in (Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json)) { $crop }
    })
    $rendered = @(foreach ($photo in $batch.Group | Where-Object status -ne 'pending-scan') {
        $previous = @($existing | Where-Object source -eq $photo.source | Sort-Object number)
        $candidates = @($pilot | Where-Object source -eq $photo.source)
        $candidates += @(foreach ($row in $manual | Where-Object { $_.source -eq $photo.source -and $_.x -ne '' }) {
            [pscustomobject]@{
                bounds = [int[]]@($row.x, $row.y, $row.width, $row.height)
                reason = $row.reason
            }
        })
        $known = @{}
        foreach ($crop in $previous) { $known[($crop.bounds -join ',')] = $true }
        $pending = @(foreach ($candidate in $candidates) {
            $key = $candidate.bounds -join ','
            if (!$known.ContainsKey($key)) {
                $known[$key] = $true
                $candidate
            }
        })
        $sheetPath = Join-Path $folder "$($photo.id)-review.jpg"
        if (!$pending.Count -and (Test-Path -LiteralPath $sheetPath)) { continue }
        $path = Join-Path $repo $photo.source
        if ((Get-FileHash -LiteralPath $path).Hash -ne $photo.sha256) { throw "Source changed: $path" }
        $original = [Drawing.Bitmap]::new($path)
        try {
            $number = if ($previous.Count) { [int]$previous[-1].number } else { 0 }
            $crops = @(foreach ($candidate in $pending) {
                $number++
                $x, $y, $w, $h = $candidate.bounds
                if ($x -lt 0 -or $y -lt 0 -or $w -le 0 -or $h -le 0 -or
                    $x + $w -gt $original.Width -or $y + $h -gt $original.Height) {
                    throw "Invalid bounds: $($photo.source) crop $number"
                }
                $rectangle = [Drawing.Rectangle]::new($x, $y, $w, $h)
                $file = '{0}-crop{1:00}.png' -f $photo.id, $number
                $crop = $original.Clone($rectangle, [Drawing.Imaging.PixelFormat]::Format32bppArgb)
                try {
                    $cropPath = Join-Path $folder $file
                    $crop.Save($cropPath, [Drawing.Imaging.ImageFormat]::Png)
                    $saved = [Drawing.Bitmap]::new($cropPath)
                    try {
                        if ($saved.Width -ne $w -or $saved.Height -ne $h) { throw "Wrong crop size: $file" }
                        foreach ($dx in @(0, ($w - 1))) {
                            foreach ($dy in @(0, ($h - 1))) {
                                if ($saved.GetPixel($dx, $dy) -ne $original.GetPixel(($x + $dx), ($y + $dy))) {
                                    throw "Crop pixel mismatch: $file"
                                }
                            }
                        }
                    } finally { $saved.Dispose() }
                } finally { $crop.Dispose() }
                [pscustomobject]@{
                    file = $file; number = $number; source = $photo.source; species = $photo.species
                    group = $photo.group; split = 'train'; kind = 'crop'; bounds = $candidate.bounds
                    decision = 'proposed'; reason = $candidate.reason
                }
            })
            Save-CropSheet $original ($previous + $crops) $folder $photo
            $crops
        } finally { $original.Dispose() }
    })
    if ($rendered.Count) {
        ConvertTo-Json -InputObject ($existing + $rendered) -Depth 5 | Set-Content -LiteralPath $manifestPath -Encoding UTF8
    }
}



