param(
    [Parameter(Mandatory)][string]$Dataset,
    [Parameter(Mandatory)][string]$Run
)
$ErrorActionPreference = 'Stop'
$dataset = (Resolve-Path -LiteralPath $Dataset).ProviderPath
$run = (Resolve-Path -LiteralPath $Run).ProviderPath
if (!(Test-Path -LiteralPath (Join-Path $run 'selection.json'))) {
    throw 'Select and save the SVM before extracting test features.'
}
Add-Type -AssemblyName System.Drawing
Add-Type -Path (Join-Path $PSScriptRoot 'src/ImageFeatures.cs') -ReferencedAssemblies System.Drawing
$split = Get-Content -LiteralPath (Join-Path $dataset 'incoming-split-with-test.json') -Raw | ConvertFrom-Json
$output = Join-Path $run 'test-features.jsonl'
$temp = "$output.tmp"
$writer = [IO.StreamWriter]::new($temp, $false, [Text.UTF8Encoding]::new($false))
try {
    foreach ($row in $split.photos | Where-Object split -eq 'test') {
        $path = Join-Path $dataset $row.path
        if ((Get-FileHash -LiteralPath $path).Hash -ne $row.sha256) {
            throw "Photo hash mismatch: $($row.path)"
        }
        $features = [MarineSee.Version2.ImageFeatures]::Extract($path)
        $writer.WriteLine((ConvertTo-Json -InputObject @{path=$row.path; features=$features} -Compress))
    }
} finally {
    $writer.Dispose()
}
Move-Item -LiteralPath $temp -Destination $output -Force
