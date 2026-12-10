"""Prueba sin hablar: la voz de Windows dice frases -> Vosk oye "Jarvis" -> Google -> orden.
No abre el navegador (lo simula) y deja el volumen como estaba.
Parte B pasa por el bucle real de escucha con un micrófono falso."""
import os
import random
import re
import struct
import tempfile
import threading
import time
import wave
import webbrowser

import pyttsx3
import speech_recognition as sr

import comandos
import jarvis

webbrowser.open = lambda url: print("   ABRIRÍA:", url) or True
os.startfile = lambda ruta: print("   ABRIRÍA programa:", ruta)

FRASES = {
    "sunflower": "Jarvis, pon Sunflower de Rex Orange County",
    "weeknd": "Jarvis, abre YouTube Music y pon Blinding Lights de The Weeknd",
    "baja": "Jarvis, baja el volumen",
    "solo": "Jarvis",
    "sube": "sube el volumen",
    "musica": "Jarvis, pon música",
    "queen": "Bohemian Rhapsody de Queen",
    "calc": "Jarvis, abre la calculadora",
    "adios": "Jarvis, apágate",
}

# 1) La voz de Windows graba cada frase a WAV y se pasa a 16 kHz
tts = pyttsx3.init()
for v in tts.getProperty("voices"):
    if "spanish" in v.name.lower():
        tts.setProperty("voice", v.id)
        break
tmp = tempfile.mkdtemp()
for k, f in FRASES.items():
    tts.save_to_file(f, os.path.join(tmp, k + ".wav"))
tts.runAndWait()
del tts
AUDIO = {}
for k in FRASES:
    ruta = os.path.join(tmp, k + ".wav")
    with wave.open(ruta) as w:
        d = sr.AudioData(w.readframes(w.getnframes()), w.getframerate(), w.getsampwidth())
    os.remove(ruta)
    AUDIO[k] = d.get_raw_data(convert_rate=16000, convert_width=2)

vosk, modelo = jarvis.cargar_modelo()  # una sola carga


def vosk_texto(audio):
    r = vosk.KaldiRecognizer(modelo, 16000)
    r.AcceptWaveform(audio)
    import json
    return json.loads(r.FinalResult()).get("text", "")


j = jarvis.Jarvis(simular=True, voz=False)
vol = comandos._nivel_actual()

print("\n=== A) Camino de Google, frase por frase ===")
for k, extra in [("sunflower", None), ("weeknd", None), ("baja", None),
                 ("solo", "sube"), ("musica", "queen"), ("calc", None)]:
    oido = vosk_texto(AUDIO[k])
    print(f"\n> {FRASES[k]!r} | Vosk oyó {oido!r} | ¿Jarvis? {j.quitar_activacion(jarvis.normalizar(oido)) is not None}")
    j.escuchar_orden = (lambda a=AUDIO.get(extra): a) if extra else None
    j.atender(AUDIO[k], vosk_texto, (lambda a=AUDIO.get(extra): a) if extra else None)

print("\n=== Sin Google (sin internet) ===")
real = j.reconocer_google


def sin_internet(audio):
    j.google_fallo = True
    j.log("Google falló (simulado: sin internet)")
    return None


j.reconocer_google = sin_internet
for k in ("baja", "sunflower"):
    print(f"\n> {FRASES[k]!r}")
    j.atender(AUDIO[k], vosk_texto)
j.reconocer_google = real
comandos._poner_volumen(j, vol)

print("\n=== B) Bucle real de escucha con micrófono falso ===")


def ruido(seg):
    return b"".join(struct.pack("<h", random.randint(-60, 60)) for _ in range(int(16000 * seg)))


# a velocidad real; 6 s de silencio entre órdenes para que Jarvis termine cada una
cinta = ruido(2) + AUDIO["sunflower"] + ruido(6) + AUDIO["solo"] + ruido(1.2) + \
    AUDIO["sube"] + ruido(6) + AUDIO["adios"] + ruido(3)


class MicFalso:
    def __init__(self, callback=None, blocksize=960, **kw):
        self.cb, self.n = callback, blocksize * 2

    def __enter__(self):
        def correr():
            for i in range(0, len(cinta), self.n):
                self.cb(cinta[i:i + self.n], self.n // 2, None, None)
                time.sleep(0.06)
            while True:
                self.cb(ruido(0.06), 960, None, None)
                time.sleep(0.06)
        threading.Thread(target=correr, daemon=True).start()
        return self

    def __exit__(self, *a):
        return False


import sounddevice as sd
sd.RawInputStream = MicFalso
jarvis.cargar_modelo = lambda: (vosk, modelo)
jarvis.escuchar(j)
comandos._poner_volumen(j, vol)
print("\nFin: Jarvis se cerró con 'apágate'.")
