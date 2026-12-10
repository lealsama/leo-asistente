# Registra Jarvis-Leonel para que arranque como ADMINISTRADOR al iniciar sesión.
# Córrelo en PowerShell abierto "Como administrador":
#   powershell -ExecutionPolicy Bypass -File .\instalar-inicio.ps1
$ErrorActionPreference = 'Stop'
$carpeta = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonw = Join-Path $carpeta '.venv\Scripts\pythonw.exe'
$script  = Join-Path $carpeta 'jarvis.py'
$nombre  = 'Jarvis-Leonel'

$esAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $esAdmin) { Write-Host 'Abre PowerShell como administrador y vuelve a correr este script.' -ForegroundColor Red; exit 1 }
if (-not (Test-Path $pythonw)) { Write-Host "No existe $pythonw" -ForegroundColor Red; exit 1 }

$usuario   = "$env:USERDOMAIN\$env:USERNAME"
$accion    = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$script`"" -WorkingDirectory $carpeta
$disparo   = New-ScheduledTaskTrigger -AtLogOn -User $usuario
$principal = New-ScheduledTaskPrincipal -UserId $usuario -LogonType Interactive -RunLevel Highest
$ajustes   = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
               -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)

Register-ScheduledTask -TaskName $nombre -Action $accion -Trigger $disparo -Principal $principal `
    -Settings $ajustes -Description 'Asistente de voz Jarvis-Leonel' -Force | Out-Null
Write-Host "Listo: la tarea '$nombre' arrancará Jarvis al iniciar sesión (con privilegios más altos)." -ForegroundColor Green
Write-Host "Para arrancarlo ahora:  Start-ScheduledTask -TaskName '$nombre'"
