$ErrorActionPreference = 'Stop'
$phase = Join-Path (Split-Path -Parent $PSScriptRoot) 'data/phase-1'
$inventory = Get-Content -LiteralPath (Join-Path $phase 'manifest.json') -Raw | ConvertFrom-Json
$rows = @($inventory | Where-Object variant -eq all)
$reviews = Get-Content -LiteralPath (Join-Path $phase 'reviews/near-duplicate-decisions.json') -Raw | ConvertFrom-Json
$minor = Get-Content -LiteralPath (Join-Path $phase 'reviews/halophila-minor-triage.json') -Raw | ConvertFrom-Json
$byPath = @{}
$parent = @{}
function Find-Observation([string]$key) {
    while ($parent[$key] -ne $key) { $key = $parent[$key] }
    return $key
}
function Join-Observation($left, $right) {
    $a = Find-Observation $left.observation_group
    $b = Find-Observation $right.observation_group
    if ([string]::CompareOrdinal($a, $b) -lt 0) { $parent[$b] = $a }
    else { $parent[$a] = $b }
}
foreach ($row in $rows) {
    if (!$row.observation_group -or $byPath.ContainsKey($row.path)) { throw "Invalid source identity: $($row.path)" }
    $byPath[$row.path] = $row
    $parent[$row.observation_group] = $row.observation_group
}
foreach ($row in $rows | Where-Object duplicate_of) {
    $target = $byPath[$row.duplicate_of]
    if (!$target -or $target.species -ne $row.species) { throw "Invalid main-folder duplicate: $($row.path)" }
    Join-Observation $row $target
}
foreach ($pair in $reviews) {
    $left = $byPath[$pair.left]
    $right = $byPath[$pair.right]
    if (!$left -or !$right -or $pair.decision -eq 'different_photos') { continue }
    if ($left.disposition -ne 'pending_review' -or $right.disposition -ne 'pending_review') { throw 'Recheck overlapping duplicate decisions' }
    Join-Observation $left $right
    if ($pair.decision -eq 'hold_cross_label_same_capture') {
        $left.disposition = $right.disposition = 'hold_label_conflict'
        $left.flags += 'cross_label_repeat_capture'
        $right.flags += 'cross_label_repeat_capture'
    } elseif ($pair.decision -eq 'same_capture' -and $left.species -eq $right.species) {
        $ranked = @($left, $right) | Sort-Object @{ Expression = { $_.width * $_.height }; Descending = $true }, path
        $ranked[1].disposition = 'duplicate_copy'
        $ranked[1].duplicate_of = $ranked[0].path
        $ranked[1].flags += 'reviewed_repeat_capture'
    } else { throw "Unrecognized duplicate disposition: $($pair.decision)" }
}
foreach ($triage in $minor | Where-Object visual_triage -eq needs_closer_review) {
    $row = $byPath[$triage.path]
    if (!$row -or $row.disposition -ne 'pending_review') { continue }
    $row.disposition = 'hold_visual_review'
    $row.flags += 'needs_closer_visual_review'
}
foreach ($row in $rows) {
    $row | Add-Member -NotePropertyName related_group -NotePropertyValue (Find-Observation $row.observation_group)
}
$summary = @(foreach ($class in $rows | Group-Object species) {
    $pending = @($class.Group | Where-Object disposition -eq pending_review)
    [pscustomobject]@{
        species = $class.Name
        files = $class.Count
        duplicate_copies = @($class.Group | Where-Object disposition -eq duplicate_copy).Count
        label_holds = @($class.Group | Where-Object disposition -eq hold_label_conflict).Count
        visual_holds = @($class.Group | Where-Object disposition -eq hold_visual_review).Count
        pending_photos = $pending.Count
        pending_groups = @($pending.related_group | Sort-Object -Unique).Count
        cleared_photos = @($class.Group | Where-Object disposition -eq cleared).Count
    }
})
foreach ($name in @('main-manifest.json','main-summary.json')) {
    if (Test-Path -LiteralPath (Join-Path $phase $name)) { throw "Preserve existing $name before rebuilding" }
}
ConvertTo-Json -InputObject $rows -Depth 5 | Set-Content -LiteralPath (Join-Path $phase 'main-manifest.json') -Encoding UTF8
ConvertTo-Json -InputObject $summary -Depth 5 | Set-Content -LiteralPath (Join-Path $phase 'main-summary.json') -Encoding UTF8
$summary | Format-Table -AutoSize

