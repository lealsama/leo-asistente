"""Prueba el nombre 'Leo' sin micrófono: texto y audio grabado con la voz de Windows -> Vosk.
Uso: .venv\\Scripts\\python.exe prueba_leo.py"""
import json
import os
import tempfile
import wave

import jarvis

j = jarvis.Jarvis(simular=True, voz=False)
fallos = 0


def revisar(texto, quiere):
    """quiere = la orden que queda (str) o None si NO debe despertar."""
    global fallos
    sale = j.quitar_activacion(jarvis.normalizar(texto))
    ok = sale == quiere
    fallos += not ok
    print("OK   " if ok else "FALLA", repr(texto), "->", repr(sale))


print("=== Texto (como lo escribe Google) ===")
for texto, quiere in [
    ("Leo, sube el volumen", "sube el volumen"),
    ("Leo", ""),
    ("Oye Leo, pon música", "pon musica"),
    ("Buenos días, Leo", "buenos dias"),
    ("Adiós Leo", "adios"),
    ("Yo leo un libro", None),
    ("Ayer leo mucho", None),
    ("Pon un video", None),
    ("El león duerme", None),
    ("Qué lío", None),
    ("Leonel, ven", None),
    ("Jarvis, sube el volumen", None),
]:
    revisar(texto, quiere)

print("\n=== Audio grabado (voz de Windows -> Vosk) ===")
import pyttsx3
import speech_recognition as sr
FRASES = ["Leo, sube el volumen", "Leo", "Oye Leo, abre la calculadora",
          "Yo leo un libro", "Pon un video", "El león duerme"]
tts = pyttsx3.init()
for v in tts.getProperty("voices"):
    if "spanish" in v.name.lower():
        tts.setProperty("voice", v.id)
        break
tmp = tempfile.mkdtemp()
for i, f in enumerate(FRASES):
    tts.save_to_file(f, os.path.join(tmp, f"{i}.wav"))
tts.runAndWait()
del tts
vosk, modelo = jarvis.cargar_modelo()
for i, f in enumerate(FRASES):
    ruta = os.path.join(tmp, f"{i}.wav")
    with wave.open(ruta) as w:
        audio = sr.AudioData(w.readframes(w.getnframes()), w.getframerate(), w.getsampwidth())
    os.remove(ruta)
    r = vosk.KaldiRecognizer(modelo, 16000)
    r.AcceptWaveform(audio.get_raw_data(convert_rate=16000, convert_width=2))
    oido = json.loads(r.FinalResult()).get("text", "")
    despierta = j.quitar_activacion(jarvis.normalizar(oido)) is not None
    quiere = f.lower().startswith(("leo", "oye leo"))
    ok = despierta == quiere
    fallos += not ok
    print("OK   " if ok else "FALLA", repr(f), "| Vosk oyó", repr(oido), "| despierta:", despierta)
os.rmdir(tmp)
print("\nTodo bien" if not fallos else f"\n{fallos} fallas")
