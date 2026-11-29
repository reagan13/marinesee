param()

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type -Path (Join-Path $PSScriptRoot 'ImageFeatures.cs') -ReferencedAssemblies System.Drawing

$workspace = Split-Path -Parent $PSScriptRoot
$repo = Split-Path -Parent $workspace
$sourceDir = Join-Path $workspace 'data/processed/augmentation/halophila-minor'
$candidateDir = Join-Path $workspace 'data/processed/candidate-svm-pilot'
$candidateFile = Join-Path $candidateDir 'candidate-features.jsonl'
$out = Join-Path $candidateDir 'augmentation-features.jsonl'
if (!(Test-Path -LiteralPath $candidateFile)) { throw 'Build the candidate feature file first.' }
if (Test-Path -LiteralPath $out) { throw 'Preserve the existing augmentation feature output before rerunning.' }

$manifest = Get-Content -LiteralPath (Join-Path $sourceDir 'manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$candidateRows = @(Get-Content -LiteralPath $candidateFile -Encoding UTF8 | ForEach-Object { $_ | ConvertFrom-Json })
$paths = [System.Collections.Generic.HashSet[string]]::new()
foreach ($row in $candidateRows) { [void]$paths.Add([string]$row.path) }

function Get-MaxDifference($left, $right) {
    $maximum = 0.0
    for ($index = 0; $index -lt $left.Length; $index++) {
        $delta = [Math]::Abs([double]$left[$index] - [double]$right[$index])
        if ($delta -gt $maximum) { $maximum = $delta }
    }
    return $maximum
}

function Get-ImagePath($row) {
    if ($row.kind -ceq 'original') { return Join-Path $repo ([string]$row.path) }
    if ($row.kind -ceq 'crop') {
        return Join-Path $workspace ('data/processed/phase-3/full-review/' + [string]$row.path)
    }
    throw "Cannot verify extractor parity for kind $($row.kind)"
}

$samples = @()
$samples += @($candidateRows | Where-Object { $_.kind -ceq 'original' -and $_.split -ceq 'train' } | Select-Object -First 1)
$samples += @($candidateRows | Where-Object { $_.kind -ceq 'crop' } | Select-Object -First 1)
$samples += @($candidateRows | Where-Object { $_.path -ceq 'assets/species/Seagrass/Enhalus acoroides dataset (all)/inaturalist/362276411_1_inat.jpg' })
$samples += @($candidateRows | Where-Object { $_.source -ceq 'assets/species/Seagrass/Enhalus acoroides dataset (all)/inaturalist/362276411_1_inat.jpg' -and $_.kind -ceq 'crop' } | Select-Object -First 1)
$parity = @()
foreach ($row in $samples) {
    $vector = [MarineSee.Version2.ImageFeatures]::Extract((Get-ImagePath $row))
    if ($vector.Length -ne 448) { throw "Unexpected extractor length for $($row.path)" }
    $difference = Get-MaxDifference $vector $row.features
    $parity += [ordered]@{ path = [string]$row.path; max_abs_difference = $difference }
    if ($difference -gt 1e-9) { throw "Extractor parity failed for $($row.path): $difference" }
}

$temporary = "$out.$PID.tmp"
$writer = [IO.StreamWriter]::new($temporary, $false, [Text.UTF8Encoding]::new($false))
try {
    foreach ($item in $manifest.images) {
        $imagePath = Join-Path $sourceDir ([string]$item.file)
        $actualHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $imagePath).Hash.ToLowerInvariant()
        if ($actualHash -ne [string]$item.sha256) { throw "Augmentation hash mismatch: $($item.file)" }
        $vector = [MarineSee.Version2.ImageFeatures]::Extract($imagePath)
        if ($vector.Length -ne 448) { throw "Unexpected feature length: $($item.file)" }
        $candidatePath = 'augmentation/halophila-minor/' + [string]$item.file
        if ($paths.Contains($candidatePath)) { throw "Candidate path collision: $candidatePath" }
        $row = [ordered]@{
            path = $candidatePath
            source = [string]$item.source
            species = [string]$item.species
            split = [string]$item.split
            group = [string]$item.group
            kind = 'augmentation'
            transform = [string]$item.transform
            factor = [double]$item.factor
            source_sha256 = [string]$item.source_sha256
            sha256 = [string]$item.sha256
            features = $vector
        }
        $writer.WriteLine((ConvertTo-Json -InputObject $row -Depth 4 -Compress))
        [void]$paths.Add($candidatePath)
    }
} finally {
    $writer.Dispose()
}
Move-Item -LiteralPath $temporary -Destination $out

$record = [ordered]@{
    output = 'version-2/data/processed/candidate-svm-pilot/augmentation-features.jsonl'
    rows = @($manifest.images).Count
    extractor = 'version-2/src/ImageFeatures.cs'
    extractor_sha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $PSScriptRoot 'ImageFeatures.cs')).Hash.ToLowerInvariant()
    output_sha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $out).Hash.ToLowerInvariant()
    extractor_parity = $parity
}
$record | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $candidateDir 'augmentation-extraction.json') -Encoding UTF8
Write-Output "Augmentation features written: $out"
