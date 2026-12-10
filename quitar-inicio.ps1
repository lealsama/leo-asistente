# Quita el inicio automático de Jarvis-Leonel. Córrelo como administrador.
$nombre = 'Jarvis-Leonel'
if (Get-ScheduledTask -TaskName $nombre -ErrorAction SilentlyContinue) {
    Stop-ScheduledTask -TaskName $nombre -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName $nombre -Confirm:$false
    Write-Host "Tarea '$nombre' eliminada." -ForegroundColor Green
} else {
    Write-Host "No había tarea '$nombre'."
}
