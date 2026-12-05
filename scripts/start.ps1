param([ValidateSet('api','ui','mysql','seed','test','evaluate','check')][string]$Target = 'api')
$ErrorActionPreference = 'Stop'
$Project = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Project
$Python = Join-Path $Project '.venv313\Scripts\python.exe'
$env:PYTHONIOENCODING = 'utf-8'
$env:STREAMLIT_SERVER_HEADLESS = 'true'
$env:TEMP = Join-Path $Project 'data\temp'
$env:TMP = $env:TEMP
New-Item -ItemType Directory -Path $env:TEMP -Force | Out-Null
switch ($Target) {
    'api' { & $Python -m uvicorn learnmate.api:app --host 127.0.0.1 --port 8000 --workers 1 }
    'ui' { & $Python -m streamlit run learnmate/ui.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false }
    'mysql' {
        # 不注册系统服务，只启动项目的独立数据目录。
        $Server = 'D:\mysql-8.0.41-winx64\bin\mysqld.exe'
        $Data = (Join-Path $Project 'data\mysql-dev').Replace('\','/')
        if (-not (Test-Path -LiteralPath (Join-Path $Data 'auto.cnf'))) { throw '专用 MySQL 尚未初始化。' }
        & $Server --no-defaults --basedir=D:/mysql-8.0.41-winx64 "--datadir=$Data" --port=3307 --bind-address=127.0.0.1 --mysqlx=0 "--tmpdir=$($env:TEMP.Replace('\','/'))" --console
    }
    'seed' { & $Python -m learnmate.cli seed }
    'test' { & $Python -m scripts.verify }
    'evaluate' { & $Python -m learnmate.cli evaluate }
    'check' { & $Python -m learnmate.cli check }
}
