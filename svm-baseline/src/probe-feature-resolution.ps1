param([ValidateRange(32, 1024)][int]$LongestSide = 256)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

$workspace = Split-Path -Parent $PSScriptRoot
$repo = Split-Path -Parent $workspace
$split = Get-Content -LiteralPath (Join-Path $workspace 'data/phase-2/split.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$holds = Get-Content -LiteralPath (Join-Path $workspace 'data/phase-3/training-holds.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$heldPaths = @($holds | ForEach-Object path)
$photos = @($split.photos | Where-Object {
    $_.split -eq 'validation' -or ($_.split -eq 'train' -and $_.path -notin $heldPaths)
})
if ($photos.Count -ne 2417) { throw 'Unexpected count of eligible originals.' }

# Compile the existing extractor in memory with only the resize target changed.
$extractor = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'ImageFeatures.cs') -Raw -Encoding UTF8
$resizeExpression = '128.0 / Math.Max(original.Width, original.Height)'
if ([regex]::Matches($extractor, [regex]::Escape($resizeExpression)).Count -ne 1) {
    throw 'The reference extractor changed. Review its resize expression before running the probe.'
}
$probe = $extractor.Replace('class ImageFeatures', 'class ResolutionProbeFeatures').
    Replace($resizeExpression, "$LongestSide.0 / Math.Max(original.Width, original.Height)")
$references = @('System.Drawing')
if ($PSVersionTable.PSEdition -eq 'Core') {
    $references += 'System.Drawing.Common', 'System.Drawing.Primitives',
        'System.Private.Windows.Core', 'System.Private.Windows.GdiPlus'
}
Add-Type -TypeDefinition $probe -ReferencedAssemblies $references

$directory = Join-Path $workspace 'data/processed/phase-4/preprocessing-audit'
[void][IO.Directory]::CreateDirectory($directory)
$out = Join-Path $directory "features-$LongestSide.jsonl"
$temp = "$out.$PID.tmp"
if (Test-Path -LiteralPath $out) { throw "Preserve the existing probe output before rerunning: $out" }

$writer = [IO.StreamWriter]::new($temp, $false, [Text.UTF8Encoding]::new($false))
try {
    $completed = 0
    foreach ($photo in $photos) {
        $features = [MarineSee.Version2.ResolutionProbeFeatures]::Extract((Join-Path $repo $photo.path))
        if ($features.Length -ne 448) { throw "Unexpected vector length: $($photo.path)" }
        $writer.WriteLine((ConvertTo-Json -InputObject ([ordered]@{
            path = $photo.path
            species = $photo.species
            group = $photo.group
            split = $photo.split
            features = $features
        }) -Depth 4 -Compress))
        $completed++
        if ($completed % 200 -eq 0) { Write-Output "Extracted $completed/$($photos.Count) originals" }
    }
} finally {
    $writer.Dispose()
}
Move-Item -LiteralPath $temp -Destination $out
Write-Output "Wrote $($photos.Count) full-photo vectors at $LongestSide pixels to $out"
