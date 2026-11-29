param([switch]$ReviewApproved)
$ErrorActionPreference = 'Stop'
if (!$ReviewApproved) { throw 'Feature extraction is paused pending crop review approval.' }
Add-Type -AssemblyName System.Drawing
Add-Type -Path (Join-Path $PSScriptRoot 'ImageFeatures.cs') -ReferencedAssemblies System.Drawing
$root = Split-Path -Parent $PSScriptRoot
$repo = Split-Path -Parent $root
$workspace = Join-Path $root 'data/processed/phase-3'
$split = Get-Content (Join-Path $root 'data/phase-2/split.json') -Raw | ConvertFrom-Json
$review = Join-Path $workspace 'full-review'
$manifests = @(Get-ChildItem -LiteralPath $review -Filter 'crops.json' -Recurse -File)
if (!$manifests.Count) { throw 'No crop review manifests found.' }
$approved = @(foreach ($manifest in $manifests) {
    $rows = Get-Content -LiteralPath $manifest.FullName -Raw | ConvertFrom-Json
    foreach ($crop in $rows | Where-Object decision -ceq 'approved') {
        $crop | Add-Member -NotePropertyName directory -NotePropertyValue $manifest.DirectoryName -PassThru
    }
})
$decisions = Get-Content (Join-Path $root 'data/phase-3/training-holds.json') -Raw | ConvertFrom-Json
$labelHolds = @($decisions | ForEach-Object path)
$training = @{}
foreach ($photo in $split.photos | Where-Object { $_.split -eq 'train' -and $_.path -notin $labelHolds }) { $training[$photo.path] = $photo }

function Write-FeatureRow($writer, [string]$path, $metadata) {
    $features = [MarineSee.Version2.ImageFeatures]::Extract($path)
    if ($features.Length -ne 448) { throw "Unexpected vector length: $path" }
    $metadata.features = $features
    $line = ConvertTo-Json -InputObject $metadata -Depth 4 -Compress
    $writer.WriteLine($line)
}

$out = Join-Path $workspace 'crop-features.jsonl'
$temp = "$out.tmp"
if ((Test-Path -LiteralPath $out) -or (Test-Path -LiteralPath $temp)) { throw 'Preserve existing feature outputs before rebuilding.' }
$writer = [IO.StreamWriter]::new($temp,$false,[Text.UTF8Encoding]::new($false))
try {
    foreach ($photo in $split.photos | Where-Object { $_.split -eq 'validation' -or $training.ContainsKey($_.path) }) {
        Write-FeatureRow $writer (Join-Path $repo $photo.path) ([ordered]@{
            path=$photo.path; source=$photo.path; species=$photo.species; group=$photo.group; split=$photo.split; kind='original'
        })
    }
    foreach ($photo in $approved) {
        $original = $training[$photo.source]
        if ($photo.kind -ne 'crop' -or !$original -or $original.group -ne $photo.group -or $original.species -ne $photo.species -or $photo.split -ne 'train') {
            throw "Invalid derived image provenance: $($photo.file)"
        }
        if ($photo.file -ne [IO.Path]::GetFileName($photo.file)) { throw "Invalid crop filename: $($photo.file)" }
        $cropPath = Join-Path $photo.directory $photo.file
        $cropId = $cropPath.Substring($review.Length + 1).Replace('\', '/')
        Write-FeatureRow $writer $cropPath ([ordered]@{
            path=$cropId; source=$photo.source; species=$photo.species; group=$photo.group; split='train'; kind=$photo.kind

        })
    }
} finally { $writer.Dispose() }
Move-Item -LiteralPath $temp -Destination $out
"Feature vectors written to $out"



