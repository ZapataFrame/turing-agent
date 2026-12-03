$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$Uv = Join-Path $PSScriptRoot 'runtime/bootstrap/uv/uv.exe'
if (!(Test-Path $Uv)) { $Uv = 'uv' }
& $Uv run --locked --offline python -m deploy.run_kiosk @args
exit $LASTEXITCODE
