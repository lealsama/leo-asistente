"""Prueba el comando de voz por texto (sin hablar; escribe en una copia de config.json).
Uso: .venv\\Scripts\\python.exe prueba_voz.py"""
import json
import os
import re
import shutil
import tempfile

import comandos
from jarvis import Jarvis, normalizar

j = Jarvis(voz=False)
dicho = []
j.decir = lambda t: dicho.append(t)
j.carpeta = tempfile.mkdtemp()
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json"), j.carpeta)
j.motor_voz, j.voz_edge, j.voz_rate, j.voz_pitch = "kokoro", *comandos.ALVARO

# (frase, motor esperado, voz edge esperada)
CASOS = [("cambia de voz", "edge", "es-ES-AlvaroNeural"),   # Alex -> Álvaro
         ("cambia de voz", "edge", "es-MX-JorgeNeural"),    # Álvaro -> normal
         ("cambia de voz", "kokoro", "es-ES-AlvaroNeural"),  # normal -> Alex (edge queda Álvaro de respaldo)
         ("usa la voz normal", "edge", "es-MX-JorgeNeural"),
         ("pon la voz de alex", "kokoro", "es-ES-AlvaroNeural"),
         ("pon la voz de alvaro", "edge", "es-ES-AlvaroNeural"),
         ("pon la voz de Álvaro", "edge", "es-ES-AlvaroNeural"),
         ("usa la voz de jarvis", "edge", "es-ES-AlvaroNeural"),
         ("ponte la voz de Alex", "kokoro", "es-ES-AlvaroNeural")]
fallos = 0
for texto, motor, voz in CASOS:
    orden = " ".join(normalizar(texto))
    hit = next(((p, a) for p, a in comandos.ORDENES if re.search(p, orden)), (None, None))
    ok = hit[1] is comandos.cambiar_voz
    if ok:
        hit[1](j, re.search(hit[0], orden))
        with open(os.path.join(j.carpeta, "config.json"), encoding="utf-8-sig") as f:
            cfg = json.load(f)
        ok = (j.motor_voz, j.voz_edge) == (motor, voz) == (cfg["motor_voz"], cfg["voz"]) \
            and cfg["voz_rate"] == j.voz_rate and cfg["voz_kokoro"] == "em_alex"
    print("OK   " if ok else "FALLA", repr(texto), "->", j.motor_voz, j.voz_edge, dicho[-1:])
    fallos += not ok
# frases que NO deben cambiar la voz
for texto in ["sube el volumen", "buenas noches", "pon musica"]:
    orden = " ".join(normalizar(texto))
    hit = next((a for p, a in comandos.ORDENES if re.search(p, orden)), None)
    ok = hit is not comandos.cambiar_voz
    print("OK   " if ok else "FALLA", repr(texto), "->", hit.__name__ if hit else None)
    fallos += not ok
shutil.rmtree(j.carpeta)
print("\nTodo bien" if not fallos else f"\n{fallos} fallas")
