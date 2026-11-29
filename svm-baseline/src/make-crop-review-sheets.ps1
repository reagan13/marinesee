$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$root=Split-Path -Parent $PSScriptRoot
$workspace=Join-Path $root 'data/processed/phase-3'
$pilot=Join-Path $workspace 'crop-pilot'
$manifest=Get-Content (Join-Path $pilot 'manifest.json') -Raw | ConvertFrom-Json
foreach($species in $manifest | Group-Object species){
    $sources=@($species.Group | Group-Object source)
    $columns=1+($sources | Measure-Object Count -Maximum).Maximum
    $grid=[Drawing.Bitmap]::new([int](300*$columns),[int](330*$sources.Count))
    $graphics=[Drawing.Graphics]::FromImage($grid)
    $font=[Drawing.Font]::new('Arial',13)
    try{
        $graphics.Clear([Drawing.Color]::White)
        $graphics.InterpolationMode='HighQualityBicubic'
        for($row=0;$row -lt $sources.Count;$row++){
            $crops=@($sources[$row].Group | Sort-Object file)
            $id=$crops[0].file.Substring(0,8)
            $original=Get-ChildItem (Join-Path $pilot 'originals') -Filter "$id-original.*" | Select-Object -First 1
            $paths=@($original.FullName)+@($crops | ForEach-Object { Join-Path $pilot $_.file })
            for($column=0;$column -lt $paths.Count;$column++){
                $img=[Drawing.Image]::FromFile($paths[$column])
                try{
                    $x=$column*300
                    $y=$row*330
                    $scale=[Math]::Min(286/$img.Width,289/$img.Height)
                    $graphics.DrawImage($img,($x+7),$y,[int]($img.Width*$scale),[int]($img.Height*$scale))
                    $label=[IO.Path]::GetFileNameWithoutExtension($paths[$column])
                    $graphics.DrawString($label,$font,[Drawing.Brushes]::Black,[single]($x+7),[single]($y+296))
                }finally{$img.Dispose()}
            }
        }
        $name=$species.Name.ToLowerInvariant().Replace(' ','-')
        $grid.Save((Join-Path $workspace "$name-review.jpg"),[Drawing.Imaging.ImageFormat]::Jpeg)
    }finally{$graphics.Dispose();$font.Dispose();$grid.Dispose()}
}

