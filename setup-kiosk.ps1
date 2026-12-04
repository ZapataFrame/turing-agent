param([switch]$Plan, [switch]$Check)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if ($Plan -and $Check) { throw 'Elige -Plan o -Check.' }
if ($Plan -or $Check) {
    $Mode = if ($Plan) { '--plan' } else { '--check' }
    & python -B -m deploy.setup_kiosk $Mode
    exit $LASTEXITCODE
}
$Uv = Join-Path $PSScriptRoot 'runtime/bootstrap/uv/uv.exe'
if (!(Test-Path $Uv)) {
    $Found = Get-Command uv -ErrorAction SilentlyContinue
    if ($Found -and ((& $Found.Source --version) -match '^uv 0\.13\.6(?:\s|$)')) { $Uv = $Found.Source }
    else {
        New-Item -ItemType Directory -Force runtime/bootstrap/uv | Out-Null
        Invoke-WebRequest 'https://github.com/astral-sh/uv/releases/download/0.13.6/uv-installer.ps1' -OutFile runtime/bootstrap/install-uv.ps1
        if ((Get-FileHash runtime/bootstrap/install-uv.ps1 -Algorithm SHA256).Hash -ne 'd00580051699bee58a2e2d9b925f45788b35f7e0fff7966fd5bedfc3c547dc7d') {
            throw 'El instalador de uv no coincide con el SHA-256 fijado.'
        }
        $Previous = $env:UV_UNMANAGED_INSTALL
        try {
            $env:UV_UNMANAGED_INSTALL = Join-Path $PSScriptRoot 'runtime/bootstrap/uv'
            & powershell -NoProfile -ExecutionPolicy Bypass -File runtime/bootstrap/install-uv.ps1
            if ($LASTEXITCODE -ne 0) { throw 'No se pudo instalar uv.' }
        } finally { $env:UV_UNMANAGED_INSTALL = $Previous }
    }
}
& $Uv run --no-project --python 3.14.9 python -B -m deploy.setup_kiosk
exit $LASTEXITCODE
