function Save-CropSheet($original, $crops, $folder, $photo) {
    $colors = @('Gold','DeepSkyBlue','SpringGreen','Magenta','OrangeRed','White')
    $scale = [Math]::Min(650 / $original.Width, 650 / $original.Height)
    $width = [int]($original.Width * $scale)
    $height = [int]($original.Height * $scale)
    $rows = [Math]::Ceiling($crops.Count / 2.0)
    $sheet = [Drawing.Bitmap]::new(1250, [int][Math]::Max(725, 60 + 245 * $rows))
    $graphics = [Drawing.Graphics]::FromImage($sheet)
    $font = [Drawing.Font]::new('Arial', 14)
    try {
        $graphics.Clear([Drawing.Color]::White)
        $graphics.InterpolationMode = 'HighQualityBicubic'
        $title = "$($photo.species) | $($photo.id) | $([IO.Path]::GetFileName($photo.source))"
        $graphics.DrawString($title, $font, [Drawing.Brushes]::Black, 12, 12)
        $graphics.DrawImage($original, 12, 46, $width, $height)
        if (!$crops.Count) {
            $graphics.DrawString($photo.reason, $font, [Drawing.Brushes]::Black, 680, 50)
        }
        $labels = @()
        for ($i = 0; $i -lt $crops.Count; $i++) {
            $crop = $crops[$i]
            $color = [Drawing.Color]::FromName($colors[$i % $colors.Count])
            $pen = [Drawing.Pen]::new($color, 2)
            $brush = [Drawing.SolidBrush]::new($color)
            $image = [Drawing.Bitmap]::new((Join-Path $folder $crop.file))
            try {
                $x, $y, $w, $h = $crop.bounds
                $left = [single](12 + $x * $width / $original.Width)
                $top = [single](46 + $y * $height / $original.Height)
                $graphics.DrawRectangle($pen, $left, $top, [single]($w * $width / $original.Width), [single]($h * $height / $original.Height))
                $labelX = [single]($left + 3)
                $labelY = [single]($top + 3)
                while (@($labels | Where-Object {
                    [Math]::Abs($_.x - $labelX) -lt 30 -and [Math]::Abs($_.y - $labelY) -lt 23
                }).Count) { $labelY += 24 }
                $labels += [pscustomobject]@{x=$labelX; y=$labelY; left=$left; top=$top; color=$color; number=$crop.number}
                $cx = 680 + 280 * ($i % 2)
                $cy = 48 + 245 * [Math]::Floor($i / 2)
                $fit = [Math]::Min(265 / $image.Width, 207 / $image.Height)
                $graphics.DrawImage($image, [int]$cx, [int]$cy, [int]($image.Width * $fit), [int]($image.Height * $fit))
                $graphics.DrawString("$($crop.number) | proposed", $font, [Drawing.Brushes]::Black, [single]$cx, [single]($cy + 210))
            } finally {
                $image.Dispose()
                $brush.Dispose()
                $pen.Dispose()
            }
        }
        foreach ($label in $labels) {
            $labelBrush = [Drawing.SolidBrush]::new($label.color)
            $leader = [Drawing.Pen]::new($label.color, 2)
            try {
                $graphics.DrawLine($leader, $label.left, $label.top, $label.x, ($label.y + 8))
                $graphics.FillRectangle($labelBrush, $label.x, $label.y, 30, 23)
                $graphics.DrawString([string]$label.number, $font, [Drawing.Brushes]::Black, $label.x, $label.y)
            } finally {
                $leader.Dispose()
                $labelBrush.Dispose()
            }
        }
        $sheet.Save((Join-Path $folder "$($photo.id)-review.jpg"), [Drawing.Imaging.ImageFormat]::Jpeg)
    } finally {
        $font.Dispose()
        $graphics.Dispose()
        $sheet.Dispose()
    }
}

