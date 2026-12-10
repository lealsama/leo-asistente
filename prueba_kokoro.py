"""Mide la voz Kokoro de Leo sin reproducir audio: carga, tiempo por frase y RAM del ayudante.
Uso: .venv\\Scripts\\python.exe prueba_kokoro.py"""
import os
import subprocess
import tempfile
import time

import jarvis


def ram_ayudante_mb():
    """RAM de los procesos de kokoro_voz.py (el python del venv es un lanzador + el real)."""
    cmd = ("(Get-CimInstance Win32_Process | Where-Object CommandLine -like '*kokoro_voz.py*' | "
           "Measure-Object WorkingSetSize -Sum).Sum")
    salida = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True).stdout
    return int(salida.strip() or 0) / 2**20


j = jarvis.Jarvis(voz=False)
t = time.time()
j._kokoro_arrancar()
ok = j._kokoro_esperar_listo()
print(f"Carga del modelo: {time.time() - t:.1f} s ({'ok' if ok else 'FALLÓ'})")
fallos = not ok
for frase in ["Listo", "Volumen al 50 por ciento",
              "Buenas noches, señor. Soy Leo. Todos los sistemas están en línea."]:
    ruta = os.path.join(tempfile.gettempdir(), "leo_prueba.wav")
    t = time.time()
    try:
        j._kokoro_wav(frase, ruta)
        print(f"{time.time() - t:4.1f} s  {os.path.getsize(ruta) // 1024} KB  {frase!r}")
        os.remove(ruta)
    except Exception as e:
        fallos = True
        print("FALLA", frase, e)
print(f"RAM del ayudante Kokoro: {ram_ayudante_mb():.0f} MB")

# respaldo: si Kokoro falla, _decir debe anotarlo y pasar a edge-tts
j._kokoro.kill()
j.voz, j.motor_voz = True, "kokoro"
j._kokoro_arrancar = lambda: (_ for _ in ()).throw(RuntimeError("prueba: Kokoro roto"))
usados = []
j._decir_edge = lambda texto: usados.append(texto)
j._decir("Hola")
ok = usados == ["Hola"] and j.kokoro_falla_hasta > time.time()
print("OK   " if ok else "FALLA", "respaldo a edge-tts cuando Kokoro falla")
fallos |= not ok
print("\nTodo bien" if not fallos else "\nHubo fallas")
