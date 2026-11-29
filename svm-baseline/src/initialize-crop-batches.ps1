$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$repo = Split-Path -Parent $root
$phase = Join-Path $root 'data/phase-3'
$out = Join-Path $root 'data/processed/phase-3/full-review'
$split = Get-Content (Join-Path $root 'data/phase-2/split.json') -Raw | ConvertFrom-Json
$holds = Get-Content (Join-Path $phase 'training-holds.json') -Raw | ConvertFrom-Json
$pilot = Get-Content (Join-Path (Split-Path -Parent $out) 'crop-pilot/manifest.json') -Raw | ConvertFrom-Json
$manual = Import-Csv (Join-Path $phase 'manual-crops.csv')
$renderedSources = @{}
foreach ($manifest in Get-ChildItem -LiteralPath $out -Filter 'crops.json' -Recurse -File -ErrorAction SilentlyContinue) {
    foreach ($crop in (Get-Content -LiteralPath $manifest.FullName -Raw | ConvertFrom-Json)) {
        $renderedSources[$crop.source] = $true
    }
}
$training = @($split.photos | Where-Object { $_.split -eq 'train' -and $_.path -notin $holds.path })
$rows = @(foreach ($species in $training | Group-Object species) {
    $slug = $species.Name.ToLowerInvariant().Replace(' ', '-')
    $index = 0
    foreach ($photo in $species.Group | Sort-Object group,path) {
        $index++
        $batch = '{0}/batch-{1:00}' -f $slug, [Math]::Ceiling($index / 12.0)
        $planned = @($manual | Where-Object source -eq $photo.path)
        $examples = @($pilot | Where-Object source -eq $photo.path)
        if (!(Test-Path -LiteralPath (Join-Path $repo $photo.path) -PathType Leaf)) { throw "Missing original $($photo.path)" }
        $status = 'pending-scan'
        if ($examples.Count) { $status = 'pilot-proposed' }
        if ($planned.Count) { $status = 'scanned-proposed' }
        if ($status -eq 'pending-scan' -and $renderedSources.ContainsKey($photo.path)) {
            $status = 'scanned-proposed'
        }
        $reason = ''
        $noCrop = @($planned | Where-Object { $_.x -eq '' })
        if ($noCrop.Count) {
            if ($planned.Count -ne 1 -or $examples.Count -or !$noCrop[0].reason.Trim()) {
                throw "Invalid original-only decision: $($photo.path)"
            }
            $status = 'scanned-original-only'
            $reason = $noCrop[0].reason
        }
        [pscustomobject]@{
            id = 'photo-{0:000}' -f $index
            batch = $batch
            source = $photo.path
            species = $photo.species
            group = $photo.group
            sha256 = $photo.sha256
            status = $status
            reason = $reason
        }
    }
})
if (@($rows.source | Sort-Object -Unique).Count -ne $training.Count) { throw 'Duplicate training paths.' }
foreach ($batch in $rows | Group-Object batch) {
    $folder = Join-Path $out $batch.Name
    $null = New-Item -ItemType Directory -Path $folder -Force
    $inventory = Join-Path $folder 'inventory.csv'
    $batch.Group | Export-Csv -LiteralPath $inventory -NoTypeInformation -Encoding UTF8
}
$rows | Export-Csv -LiteralPath (Join-Path $out 'queue.csv') -NoTypeInformation -Encoding UTF8
$rows | Group-Object status | Select-Object Name,Count

