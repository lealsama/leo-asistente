"""Muestras de voz con Kokoro (local, sin internet). No reproduce audio.
Uso: .venv_kokoro\\Scripts\\python.exe muestras_kokoro.py"""
import ctypes
import os
import time

import soundfile as sf
from kokoro_onnx import Kokoro

CARPETA = os.path.dirname(os.path.abspath(__file__))
VOCES = os.path.join(CARPETA, "voces_kokoro")
FRASE = ("Buenas noches, señor. Soy Leo. Todos los sistemas están en línea. "
         "Mañana en Comayagua habrá 28 grados.")
MUESTRAS = [("muestra_kokoro_alex.wav", "em_alex", 1.0),
            ("muestra_kokoro_dora.wav", "ef_dora", 1.0),
            ("muestra_kokoro_alex_lento.wav", "em_alex", 0.9)]


class _Mem(ctypes.Structure):
    _fields_ = [(n, ctypes.c_size_t) for n in (
        "cb", "PageFaultCount", "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
        "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
        "PagefileUsage", "PeakPagefileUsage")]


def ram_mb():
    m = _Mem()
    m.cb = ctypes.sizeof(m)
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(m), m.cb)
    return m.WorkingSetSize / 2**20, m.PeakWorkingSetSize / 2**20


t = time.time()
k = Kokoro(os.path.join(VOCES, "kokoro-v1.0.int8.onnx"), os.path.join(VOCES, "voices-v1.0.bin"))
print(f"Carga: {time.time() - t:.1f} s, RAM {ram_mb()[0]:.0f} MB")
for nombre, voz, vel in MUESTRAS:
    t = time.time()
    audio, tasa = k.create(FRASE, voice=voz, speed=vel, lang="es")
    seg = time.time() - t
    sf.write(os.path.join(CARPETA, nombre), audio, tasa)
    print(f"{nombre}: genera {seg:.1f} s para {len(audio) / tasa:.1f} s de audio")
ahora, pico = ram_mb()
print(f"RAM ahora {ahora:.0f} MB, pico {pico:.0f} MB")
