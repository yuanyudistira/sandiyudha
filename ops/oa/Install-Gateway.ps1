$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$lock = Join-Path $PSScriptRoot 'requirements-windows.lock'
if ((Get-FileHash -Algorithm SHA256 $lock).Hash -ne 'b5a03e1434e07a6f24650fa3ebc454c1a295ef9989c00cd216178264e786731d') { throw 'Lock mismatch' }
$target = Join-Path $root '.venv-oa-proxy'
if (Test-Path -LiteralPath $target) { throw 'Existing environment. Use Test-Gateway.ps1.' }
$python = Join-Path $env:APPDATA 'uv\python\cpython-3.12-windows-x86_64-none\python.exe'
if ((& $python -I -B -c 'import sys; print(sys.version.split()[0])') -ne '3.12.13') { throw 'Python 3.12.13 required' }
uv venv --no-python-downloads --python $python $target
if ($LASTEXITCODE) { throw 'venv failure' }
$exe = Join-Path $target 'Scripts\python.exe'
uv pip sync --no-python-downloads --python $exe --require-hashes --only-binary ':all:' $lock
if ($LASTEXITCODE) { throw 'Sync failure' }
uv pip check --python $exe
if ($LASTEXITCODE) { throw 'Dependency failure' }
& (Join-Path $PSScriptRoot 'Test-Gateway.ps1')
