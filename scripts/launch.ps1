$ErrorActionPreference = 'Stop'
$Project = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Project
$Python = Join-Path $Project '.venv313\Scripts\python.exe'
$Local = Join-Path $Project '.local'
New-Item -ItemType Directory -Path $Local -Force | Out-Null
$env:TEMP = Join-Path $Project 'data\temp'
$env:TMP = $env:TEMP
$env:PYTHONIOENCODING = 'utf-8'
$env:STREAMLIT_SERVER_HEADLESS = 'true'
$env:STREAMLIT_BROWSER_GATHERUSAGESTATS = 'false'
New-Item -ItemType Directory -Path $env:TEMP -Force | Out-Null
function Port-Open([int]$Port) {
    $Client = New-Object System.Net.Sockets.TcpClient
    try { $Task = $Client.ConnectAsync('127.0.0.1', $Port); return ($Task.Wait(300) -and $Client.Connected) }
    catch { return $false }
    finally { $Client.Dispose() }
}
function Wait-Port([int]$Port) {
    for ($i=0; $i -lt 60; $i++) { if (Port-Open $Port) { return }; Start-Sleep -Milliseconds 500 }
    throw "端口 $Port 未就绪，请查看 .local 下的日志。"
}
$Started = @()
if (-not (Port-Open 3307) -and (Test-Path -LiteralPath (Join-Path $Project 'data\mysql-dev\auto.cnf'))) {
    $Args = @('--no-defaults','--basedir=D:/mysql-8.0.41-winx64',"--datadir=$($Project.Replace('\','/'))/data/mysql-dev",'--port=3307','--bind-address=127.0.0.1','--mysqlx=0',"--tmpdir=$($env:TEMP.Replace('\','/'))",'--console')
    $P = Start-Process -FilePath 'D:\mysql-8.0.41-winx64\bin\mysqld.exe' -ArgumentList $Args -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $Local 'mysql-out.log') -RedirectStandardError (Join-Path $Local 'mysql-error.log')
    $Started += @{role='mysql'; pid=$P.Id}
    Wait-Port 3307
}
if (-not (Port-Open 8000)) {
    $P = Start-Process -FilePath $Python -ArgumentList @('-m','uvicorn','learnmate.api:app','--host','127.0.0.1','--port','8000','--workers','1') -WorkingDirectory $Project -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $Local 'api-out.log') -RedirectStandardError (Join-Path $Local 'api-error.log')
    $Started += @{role='api'; pid=$P.Id}
    Wait-Port 8000
}
if (-not (Port-Open 8501)) {
    $P = Start-Process -FilePath $Python -ArgumentList @('-m','streamlit','run','learnmate/ui.py','--server.address','127.0.0.1','--server.port','8501','--browser.gatherUsageStats','false') -WorkingDirectory $Project -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $Local 'ui-out.log') -RedirectStandardError (Join-Path $Local 'ui-error.log')
    $Started += @{role='ui'; pid=$P.Id}
    Wait-Port 8501
}
$Started | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $Local 'launched-processes.json') -Encoding UTF8
Write-Host 'LearnMate 已启动：http://127.0.0.1:8501'
Write-Host '接口文档：http://127.0.0.1:8000/docs'
