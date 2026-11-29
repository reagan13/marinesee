param()
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type -Path (Join-Path $PSScriptRoot 'ImageFeatures.cs') -ReferencedAssemblies System.Drawing
$root = Split-Path -Parent $PSScriptRoot
$repo = Split-Path -Parent $root
$splitPath = Join-Path $root 'data/phase-2/split.json'
$split = Get-Content -LiteralPath $splitPath -Raw -Encoding UTF8 | ConvertFrom-Json
$test = @($split.photos | Where-Object { $_.split -eq 'test' })
if ($test.Count -ne 471) { throw "Expected 471 test photos, found $($test.Count)" }
$outDir = Join-Path $root 'data/processed/phase-5'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$featurePath = Join-Path $outDir 'test-features.jsonl'
$manifestPath = Join-Path $outDir 'test-features-manifest.json'
if ((Test-Path -LiteralPath $featurePath) -or (Test-Path -LiteralPath (Join-Path $outDir 'test-features.jsonl.tmp'))) {
    throw 'Preserve existing Phase 5 test feature output before rebuilding.'
}
$extractorPath = Join-Path $PSScriptRoot 'ImageFeatures.cs'
$extractorHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $extractorPath).Hash.ToLowerInvariant()
$splitHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $splitPath).Hash.ToLowerInvariant()
$writer = [IO.StreamWriter]::new((Join-Path $outDir 'test-features.jsonl.tmp'), $false, [Text.UTF8Encoding]::new($false))
try {
    foreach ($photo in $test) {
        $absolute = Join-Path $repo $photo.path
        if (!(Test-Path -LiteralPath $absolute -PathType Leaf)) { throw "Missing test photo: $($photo.path)" }
        $features = [MarineSee.Version2.ImageFeatures]::Extract($absolute)
        if ($features.Length -ne 448) { throw "Unexpected vector length: $($photo.path)" }
        $row = [ordered]@{
            path = $photo.path
            source = $photo.path
            species = $photo.species
            group = $photo.group
            split = 'test'
            kind = 'original'
            features = @($features)
        }
        $writer.WriteLine((ConvertTo-Json -InputObject $row -Depth 4 -Compress))
    }
} finally {
    $writer.Dispose()
}
Move-Item -LiteralPath (Join-Path $outDir 'test-features.jsonl.tmp') -Destination $featurePath
$manifest = [ordered]@{
    feature_file = 'version-2/data/processed/phase-5/test-features.jsonl'
    feature_file_sha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $featurePath).Hash.ToLowerInvariant()
    count = $test.Count
    extractor = 'version-2/src/ImageFeatures.cs'
    extractor_sha256 = $extractorHash
    split_sha256 = $splitHash
}
[IO.File]::WriteAllText($manifestPath, ((ConvertTo-Json -InputObject $manifest -Depth 4) + "`n"), [Text.UTF8Encoding]::new($false))
"Test features written: $featurePath"
