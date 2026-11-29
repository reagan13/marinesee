$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$repo = Split-Path -Parent $root
$source = Join-Path $repo 'assets/species/Seagrass'
$out = Join-Path $root 'data/phase-1'
if (Test-Path -LiteralPath $out) { throw "Audit exists at $out. Preserve it before rebuilding." }
Add-Type -AssemblyName System.Drawing
$species = @('Cymodocea rotundata','Cymodocea serrulata','Enhalus acoroides','Halodule pinifolia','Halodule uninervis','Halophila minor','Halophila ovalis','Syringodium isoetifolium','Thalassia hemprichii')
$missing = [Collections.Generic.List[object]]::new()
$photos = @(foreach ($name in $species) {
    $base = if ($name -eq 'Cymodocea rotundata') { "$name dataset" } else { "$name dataset (all)" }
    foreach ($variant in @($base, "$name dataset (research-grade)")) {
        $folder = Join-Path $source $variant
        $files = @(Get-ChildItem -LiteralPath $folder -Recurse -File | Where-Object Extension -match '^\.(jpg|jpeg|png)$' | Sort-Object FullName)
        $meta = @{}
        $onDisk = @{}
        foreach ($file in $files) { $onDisk[$file.Name] = $true }
        foreach ($row in Import-Csv -LiteralPath (Join-Path $folder 'metadata.csv')) {
            if ($meta.ContainsKey($row.file)) { throw "Duplicate metadata filename $($row.file) in $folder" }
            $meta[$row.file] = $row
            if (!$onDisk.ContainsKey($row.file)) {
                $missing.Add([pscustomobject]@{ folder=$variant; file=$row.file; url=$row.url; observation_id=$row.observation })
            }
        }
        foreach ($file in $files) {
            $row = $meta[$file.Name]
            $photoId = if ($row.url -match '/photos/(\d+)/') { $Matches[1] }
            $obs = $row.observation
            $path = $file.FullName.Substring($repo.Length + 1).Replace('\','/')
            $fileHash = (Get-FileHash -LiteralPath $file.FullName).Hash.ToLowerInvariant()
            $width = $height = $hash = $decodeError = $null
            $image = $thumbnail = $graphics = $null
            try {
                $image = [Drawing.Image]::FromFile($file.FullName)
                $width = $image.Width
                $height = $image.Height
                $thumbnail = [Drawing.Bitmap]::new(9, 8)
                $graphics = [Drawing.Graphics]::FromImage($thumbnail)
                $graphics.InterpolationMode = 'HighQualityBicubic'
                $graphics.DrawImage($image, 0, 0, 9, 8)
                $bits = [Text.StringBuilder]::new(64)
                for ($y=0; $y -lt 8; $y++) {
                    $previous = -1
                    for ($x=0; $x -lt 9; $x++) {
                        $pixel = $thumbnail.GetPixel($x,$y)
                        $gray = 299 * $pixel.R + 587 * $pixel.G + 114 * $pixel.B
                        if ($x -gt 0) { $null = $bits.Append([int]($previous -gt $gray)) }
                        $previous = $gray
                    }
                }
                $hash = [Convert]::ToUInt64($bits.ToString(), 2).ToString('x16')
            } catch {
                $decodeError = $_.Exception.GetBaseException().Message
            } finally {
                if ($graphics) { $graphics.Dispose() }
                if ($thumbnail) { $thumbnail.Dispose() }
                if ($image) { $image.Dispose() }
            }
            [pscustomobject]@{
                path=$path; species=$name
                variant=$(if ($variant -eq $base) { 'all' } else { 'research-grade' })
                source=$row.source; observation_id=$obs
                observation_group=$(if ($obs -and $row.source) { "$($row.source):$obs" })
                photo_id=$photoId; photo_url=$row.url
                observation_url=$(if ($row.source -eq 'inaturalist' -and $obs -match '^\d+$') { "https://www.inaturalist.org/observations/$obs" })
                source_observation_grade=$row.quality_grade; license=$row.license; attribution=$null
                sha256=$fileHash; dhash=$hash; width=$width; height=$height; decode_error=$decodeError
                disposition='pending_review'; duplicate_of=$null; flags=@()
                reviewer_label=$null; reviewer_notes=$null
            }
        }
    }
})

# Link all matching bytes and provider IDs, including transitive matches.
$byHash = @{}
$byId = @{}
$byPath = @{}
$parent = @{}
function Find-Root([string]$path) {
    while ($parent[$path] -ne $path) { $path = $parent[$path] }
    return $path
}
foreach ($photo in $photos) {
    $byPath[$photo.path] = $photo
    $parent[$photo.path] = $photo.path
    if (!$byHash.ContainsKey($photo.sha256)) { $byHash[$photo.sha256] = [Collections.Generic.List[string]]::new() }
    $byHash[$photo.sha256].Add($photo.path)
    if ($photo.source -and $photo.photo_id) {
        $key = "$($photo.source):$($photo.photo_id)"
        if (!$byId.ContainsKey($key)) { $byId[$key] = [Collections.Generic.List[string]]::new() }
        $byId[$key].Add($photo.path)
    }
}
$exact = @(foreach ($index in @(@{type='sha256'; map=$byHash}, @{type='source_photo_id'; map=$byId})) {
    foreach ($key in $index.map.Keys | Sort-Object) {
        $paths = $index.map[$key]
        if ($paths.Count -lt 2) { continue }
        foreach ($path in $paths) { $parent[(Find-Root $path)] = Find-Root $paths[0] }
        [pscustomobject]@{ type=$index.type; key=$key; paths=$paths.ToArray() }
    }
})
$components = @{}
foreach ($photo in $photos) {
    $key = Find-Root $photo.path
    if (!$components.ContainsKey($key)) { $components[$key] = [Collections.Generic.List[object]]::new() }
    $components[$key].Add($photo)
}
foreach ($members in $components.Values) {
    $conflict = @($members.species | Sort-Object -Unique).Count -gt 1
    $first = $members | Where-Object { !$_.decode_error } | Sort-Object @{Expression={!$_.observation_group -or !$_.photo_id}}, @{Expression={$_.variant -ne 'all'}}, path | Select-Object -First 1
    foreach ($photo in $members) {
        if (!$photo.observation_group -or !$photo.photo_id) { $photo.flags += 'source_identity_pending' }
        if (!$photo.license -or !$photo.attribution) { $photo.flags += 'attribution_or_license_pending' }
        $photo.flags += 'visual_label_pending'
        if ($conflict) { $photo.flags += 'cross_label_duplicate' }
        if ($photo.decode_error) {
            $photo.disposition = 'unreadable'
        } elseif ($conflict) {
            $photo.disposition = 'hold_label_conflict'
        } elseif ($photo.path -ne $first.path) {
            $photo.disposition = 'duplicate_copy'
            $photo.duplicate_of = $first.path
        }
    }
}
$summary = @(foreach ($name in $species) {
    $rows = @($photos | Where-Object species -eq $name)
    $pending = @($rows | Where-Object disposition -eq pending_review)
    [pscustomobject]@{
        species=$name; files=$rows.Count
        source_files=@($rows | Where-Object variant -eq all).Count
        duplicate_copies=@($rows | Where-Object disposition -eq duplicate_copy).Count
        unreadable=@($rows | Where-Object disposition -eq unreadable).Count
        label_conflict=@($rows | Where-Object disposition -eq hold_label_conflict).Count
        pending_photos=$pending.Count
        pending_observations=@($pending.observation_group | Where-Object { $_ } | Sort-Object -Unique).Count
        cleared_photos=0
    }
})
Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
public static class AuditDistances {
    public static IEnumerable<int[]> Pairs(ulong[] hashes, int limit) {
        for (int i = 0; i < hashes.Length; i++) {
            for (int j = i + 1; j < hashes.Length; j++) {
                ulong bits = hashes[i] ^ hashes[j];
                int distance = 0;
                while (bits != 0 && distance <= limit) {
                    bits &= bits - 1;
                    distance++;
                }
                if (distance <= limit) yield return new[] { i, j, distance };
            }
        }
    }
}
'@
$candidates = @($photos | Where-Object { $_.disposition -eq 'pending_review' -and $_.dhash })
[UInt64[]]$hashes = @($candidates | ForEach-Object { [Convert]::ToUInt64($_.dhash,16) })
$near = @(foreach ($pair in [AuditDistances]::Pairs($hashes, 4)) {
    $left = $candidates[$pair[0]]
    $right = $candidates[$pair[1]]
    if ($left.observation_group -and $left.observation_group -eq $right.observation_group -and $left.species -eq $right.species) { continue }
    [pscustomobject]@{
        left=$left.path; right=$right.path; hamming=$pair[2]
        cross_label=($left.species -ne $right.species); reviewer_decision=$null
    }
})
$null = New-Item -ItemType Directory -Path $out
function Save-AuditJson([string]$name, $value) {
    ConvertTo-Json -InputObject $value -Depth 5 | Set-Content -LiteralPath (Join-Path $out $name) -Encoding UTF8
}
Save-AuditJson 'manifest.json' $photos
Save-AuditJson 'exact-links.json' $exact
Save-AuditJson 'near-duplicate-review.json' $near
Save-AuditJson 'missing-files.json' ($missing.ToArray())
Save-AuditJson 'summary.json' $summary
$summary | Format-Table -AutoSize

