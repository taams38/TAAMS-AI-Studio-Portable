$ErrorActionPreference = 'Stop'
$dest = Join-Path $PSScriptRoot 'Engines\Python'
if (Test-Path (Join-Path $dest 'python.exe')) { Write-Host 'Python portable deja present.'; exit }
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$zip = Join-Path $env:TEMP ('taams-python-' + [guid]::NewGuid().ToString('N') + '.zip')
try {
    Invoke-WebRequest -UseBasicParsing -Uri 'https://www.python.org/ftp/python/3.13.11/python-3.13.11-embed-amd64.zip' -OutFile $zip
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    Expand-Archive -LiteralPath $zip -DestinationPath $dest -Force
    & (Join-Path $dest 'python.exe') --version
    if ($LASTEXITCODE -ne 0) { throw 'Python portable ne demarre pas.' }
    Write-Host 'Preparation terminee. Lancez Demarrer.bat.'
} finally { Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue }
