# Cierra Jarvis cuando corre en segundo plano (también puedes decir "Jarvis, apágate").
$p = Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" |
     Where-Object { $_.CommandLine -like '*jarvis.py*' }
if ($p) { $p | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }; "Jarvis cerrado."; exit }

# Si Jarvis corre como administrador, sin admin no se ve su línea de comandos:
# este script se vuelve a abrir como administrador (Windows pide permiso).
$esAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$ocultos = Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" | Where-Object { -not $_.CommandLine }
if ($ocultos -and -not $esAdmin) {
    Start-Process powershell.exe -Verb RunAs -WindowStyle Hidden -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    "Pidiendo permiso de administrador para cerrar Jarvis..."
} else {
    "Jarvis no estaba abierto."
}
