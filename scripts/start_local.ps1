# Start the installed Windows development runtime and its job worker.
$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot
$runtime = Join-Path $env:LOCALAPPDATA 'AgroShiftRuntime'
$python = Join-Path $runtime 'python-embed/python.exe'
$node = Join-Path $runtime 'node-v22.22.0-win-x64/node.exe'
$env:DJANGO_DEBUG = '1'
$env:POSTGRES_HOST = '127.0.0.1'
$env:POSTGRES_PORT = '55437'
function Test-AgroShiftListener([int]$Port) {
    [bool](Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)
}
if (!(Test-AgroShiftListener 55437)) {
    & "$runtime/postgres/pgsql/bin/pg_ctl.exe" start -D "$runtime/phase1-pg" -o '-h 127.0.0.1 -p 55437' -l "$runtime/phase1-pg.log" -w
    if ($LASTEXITCODE) { throw 'Local PostgreSQL could not start.' }
}
if (!(Test-AgroShiftListener 8000)) {
    Start-Process $python -WorkingDirectory "$project/backend" -WindowStyle Hidden -ArgumentList @('-c','"import os,sys,runpy;sys.path.insert(0,os.getcwd());runpy.run_path(''manage.py'',run_name=''__main__'')"','runserver','127.0.0.1:8000','--noreload')
}
$workers = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object {
    $_.ExecutablePath -eq (Resolve-Path $python).Path -and $_.CommandLine -match 'supervise_worker\.py|run_data_worker'
}
if (!$workers) {
    Start-Process $python -WorkingDirectory $project -WindowStyle Hidden -ArgumentList 'scripts/supervise_worker.py' -RedirectStandardError "$runtime/review-worker.err" -RedirectStandardOutput "$runtime/review-worker.log"
}
if (!(Test-AgroShiftListener 5173)) {
    Start-Process $node -WorkingDirectory "$project/frontend" -WindowStyle Hidden -ArgumentList 'node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173 --strictPort'
}
