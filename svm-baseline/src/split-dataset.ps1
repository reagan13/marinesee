$ErrorActionPreference = 'Stop'
$data = Join-Path (Split-Path -Parent $PSScriptRoot) 'data'
$out = Join-Path $data 'phase-2'
$selection = Join-Path $out 'split.json'
if (Test-Path -LiteralPath $selection) { throw 'Preserve the existing split before rebuilding.' }
$inventory = Get-Content -LiteralPath (Join-Path $data 'phase-1/main-manifest.json') -Raw | ConvertFrom-Json
$eligible = @($inventory | Where-Object disposition -eq pending_review)
$seed = 'marinesee-version-2-split-42'
$sha = [Security.Cryptography.SHA256]::Create()
try {
    $groups = @(foreach ($group in $eligible | Group-Object related_group) {
        $labels = @($group.Group.species | Sort-Object -Unique)
        if ($labels.Count -ne 1) { throw "Conflicting labels in group $($group.Name)" }
        $bytes = [Text.Encoding]::UTF8.GetBytes("$seed/$($group.Name)")
        [pscustomobject]@{
            id = $group.Name
            species = $labels[0]
            rank = [BitConverter]::ToString($sha.ComputeHash($bytes))
            photos = $group.Group
        }
    })
} finally { $sha.Dispose() }
$rows = @(foreach ($class in $groups | Group-Object species) {
    $ordered = @($class.Group | Sort-Object rank, id)
    if ($ordered.Count -lt 3) { throw "Fewer than three groups for $($class.Name)" }
    $minimum = if ($ordered.Count -ge 6) { 2 } else { 1 }
    $heldOut = [Math]::Max($minimum, [Math]::Round($ordered.Count * 0.15, [MidpointRounding]::AwayFromZero))
    for ($i = 0; $i -lt $ordered.Count; $i++) {
        $partition = if ($i -lt $heldOut) { 'test' } elseif ($i -lt (2 * $heldOut)) { 'validation' } else { 'train' }
        foreach ($photo in $ordered[$i].photos | Sort-Object path) {
            [pscustomobject]@{
                path = $photo.path
                species = $photo.species
                group = $ordered[$i].id
                observation_id = $photo.observation_id
                sha256 = $photo.sha256
                split = $partition
            }
        }
    }
})
if ($rows.Count -ne $eligible.Count -or @($rows.path | Sort-Object -Unique).Count -ne $eligible.Count) { throw 'Split does not cover the eligible pool exactly once.' }
foreach ($key in @('group','sha256')) {
    foreach ($group in $rows | Group-Object $key) {
        if (@($group.Group.split | Sort-Object -Unique).Count -ne 1) { throw "Split overlap for $key $($group.Name)" }
    }
}
$counts = @(foreach ($class in $rows | Group-Object species) {
    foreach ($part in $class.Group | Group-Object split) {
        [pscustomobject]@{
            species = $class.Name; split = $part.Name; photos = $part.Count
            groups = @($part.Group.group | Sort-Object -Unique).Count
        }
    }
})
if ($counts.Count -ne 27) { throw 'Every species must appear in all three partitions.' }
$null = New-Item -ItemType Directory -Path $out -Force
$inputPath = Join-Path $data 'phase-1/main-manifest.json'
$payload = [ordered]@{
    seed = $seed
    source_sha256 = (Get-FileHash -LiteralPath $inputPath).Hash.ToLowerInvariant()
    label_basis = 'local species folder'
    target_group_ratios = [ordered]@{train=0.70; validation=0.15; test=0.15}
    counts = $counts
    photos = $rows
}
ConvertTo-Json -InputObject $payload -Depth 5 | Set-Content -LiteralPath $selection -Encoding UTF8
foreach ($part in $rows | Group-Object split) {
    "$($part.Name): $($part.Count) photos across $(@($part.Group.group | Sort-Object -Unique).Count) groups"
}

