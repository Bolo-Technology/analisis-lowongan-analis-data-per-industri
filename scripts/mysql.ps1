# Kelola MySQL portable (fallback tanpa admin).
#
#   .\scripts\mysql.ps1 start
#   .\scripts\mysql.ps1 status
#   .\scripts\mysql.ps1 stop
#
# MySQL standar yang sudah terpasang sebagai service tidak memerlukan skrip ini.

param(
    [ValidateSet("start", "stop", "status")]
    [string]$Action = "status"
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Bin = Join-Path $Root ".tools\mysql\mysql-8.4.9-winx64\bin"
$Data = Join-Path $Root ".tools\mysql-data"
$Port = 3307
$OutLog = Join-Path $Root ".tools\mysqld.out.log"
$ErrLog = Join-Path $Root ".tools\mysqld.err.log"

if (-not (Test-Path (Join-Path $Bin "mysqld.exe"))) {
    Write-Error "MySQL portable tidak ditemukan di $Bin. Lihat docs/setup_mysql.md."
}

function Test-Server {
    $ErrorActionPreference = "Continue"
    $null = & (Join-Path $Bin "mysqladmin.exe") --host=127.0.0.1 --port=$Port --user=root ping 2>&1
    return $LASTEXITCODE -eq 0
}

switch ($Action) {
    "start" {
        if (Test-Server) {
            Write-Output "MySQL sudah berjalan di 127.0.0.1:$Port."
            break
        }
        New-Item -ItemType Directory -Force -Path $Data | Out-Null
        Start-Process -FilePath (Join-Path $Bin "mysqld.exe") `
            -ArgumentList "--basedir=$Root\.tools\mysql\mysql-8.4.9-winx64", `
                          "--datadir=$Data", "--port=$Port", "--bind-address=127.0.0.1", `
                          "--mysqlx=OFF", "--console" `
            -RedirectStandardOutput $OutLog -RedirectStandardError $ErrLog `
            -WindowStyle Hidden | Out-Null
        for ($i = 0; $i -lt 20; $i++) {
            Start-Sleep -Milliseconds 500
            if (Test-Server) {
                Write-Output "MySQL berjalan di 127.0.0.1:$Port (data: $Data)."
                break
            }
        }
        if (-not (Test-Server)) {
            Write-Error "MySQL gagal start. Lihat $ErrLog."
        }
    }
    "stop" {
        if (-not (Test-Server)) {
            Write-Output "MySQL tidak berjalan."
            break
        }
        & (Join-Path $Bin "mysqladmin.exe") --host=127.0.0.1 --port=$Port --user=root shutdown
        Write-Output "MySQL dihentikan."
    }
    "status" {
        if (Test-Server) {
            Write-Output "MySQL AKTIF di 127.0.0.1:$Port."
        }
        else {
            Write-Output "MySQL TIDAK berjalan di 127.0.0.1:$Port."
        }
    }
}
