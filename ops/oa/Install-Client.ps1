$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$lock = Join-Path $PSScriptRoot 'client-privacy-windows.lock'
if ((Get-FileHash -Algorithm SHA256 $lock).Hash -ne '44446a9cf95515f11678c1634fcbadc066ffcce10adf741b70f18be20a3419a1') { throw 'Lock mismatch' }
$target = Join-Path $root '.venv-oa-client'
if (Test-Path -LiteralPath $target) { throw 'Client already exists.' }
$python = Join-Path $env:APPDATA 'uv\python\cpython-3.12-windows-x86_64-none\python.exe'
$pin = 'fccabb79e49496d3d93a1dd9f10bfb95d40cd96db5d38ab7cf6243e9fad8027b'
$wheelDir = Join-Path $root 'output\oa-sdk'
$wheel = Join-Path $wheelDir 'sandiraksa-1.1.0.dev6-py3-none-any.whl'
if (!(Test-Path -LiteralPath $wheel -PathType Leaf)) {
    gh run download 52888479160 -R yuanyudistira/sandiyudha -n "sdk-wheel-$pin" -D $wheelDir
    if ($LASTEXITCODE) { throw 'Supply the pinned SDK wheel in output\oa-sdk.' }
}
if ((Get-FileHash $wheel).Hash -ne $pin) { throw 'SDK mismatch' }
$env:UV_PROJECT_ENVIRONMENT = $target
$env:UV_PYTHON_DOWNLOADS = 'never'
Push-Location $root
try {
    uv sync --locked --extra dev --no-editable --python $python
    if ($LASTEXITCODE) { throw 'Application sync failed' }
    $exe = Join-Path $target 'Scripts\python.exe'
    uv pip install --python $exe --no-deps $wheel
    if ($LASTEXITCODE) { throw 'SDK install failed' }
    uv pip install --python $exe --only-binary ':all:' --require-hashes -r $lock
    if ($LASTEXITCODE) { throw 'Client dependencies failed' }
    uv pip check --python $exe
    if ($LASTEXITCODE) { throw 'Dependency check failed' }
} finally { Pop-Location }
