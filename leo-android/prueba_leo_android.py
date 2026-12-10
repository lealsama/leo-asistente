"""Prueba leo.py en la PC: finge los comandos termux-*, am, pm, el clima y Gemini (no toca nada real).
Uso: python prueba_leo_android.py"""
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leo  # noqa: E402

leo.CARPETA = tempfile.mkdtemp()
comandos = []          # lo que Leo mandó a correr
oidos = []             # respuestas de "termux-speech-to-text" en orden
volumen = {"music": 7}
PAQUETES = ["com.whatsapp", "com.google.android.youtube", leo.YT_MUSIC, "com.sec.android.app.camera",
            "com.sec.android.app.popupcalculator", "com.android.settings", "com.android.chrome",
            "com.spotify.music", "com.zhiliaoapp.musically", "com.discord", "com.instagram.android",
            "com.google.android.gm", "com.google.android.apps.maps", "com.duolingo"]


def falso(cmd, espera=30):
    comandos.append(cmd)
    if cmd[0] == "termux-volume":
        if len(cmd) == 3:
            volumen[cmd[1]] = int(cmd[2])
            return ""
        return json.dumps([{"stream": "ring", "volume": 5, "max_volume": 15},
                           {"stream": "music", "volume": volumen["music"], "max_volume": 15}])
    if cmd[0] == "termux-battery-status":
        return json.dumps({"percentage": 83, "status": "CHARGING", "plugged": "PLUGGED_USB"})
    if cmd[:4] == ["settings", "get", "system", "screen_brightness"]:
        return "128"
    if cmd[:3] == ["pm", "list", "packages"]:
        return "\n".join("package:" + p for p in PAQUETES)
    if cmd[:3] == ["cmd", "package", "resolve-activity"]:
        return f"priority=0 preferredOrder=0\n{cmd[-1]}/.Principal"
    if cmd[0] == "termux-speech-to-text":
        return oidos.pop(0) if oidos else ""
    return ""


def clima_falso(url, cuerpo=None, cabeceras=None, espera=10):
    if "open-meteo" in url:
        return {"current": {"temperature_2m": 27.6, "weather_code": 2},
                "daily": {"temperature_2m_min": [19.2], "temperature_2m_max": [31.4],
                          "precipitation_probability_max": [20]}}
    raise AssertionError("no debía llamar a " + url)


leo.ejecutar = falso
leo.leer_json = clima_falso
j = leo.Leo()
j.hablar = False
fallos = 0


def revisar(frase, dice=None, cmd=None, nombre=None):
    """dice: texto (o regex) que debe decir; cmd: lista que debe aparecer entre los comandos."""
    global fallos
    j.dicho.clear()
    comandos.clear()
    leo.procesar(j, frase)
    ok = True
    if dice is not None:
        ok &= any(re.fullmatch(dice, d) for d in j.dicho)
    if cmd is not None:
        ok &= cmd in comandos
    fallos += not ok
    print("OK   " if ok else "FALLA", repr(frase), "->", j.dicho, "" if ok else comandos[-3:])


# volumen (máximo 15 pasos en el teléfono)
revisar("Leo, volumen al 40", "Volumen al 40 por ciento", ["termux-volume", "music", "6"])
revisar("sube el volumen", "Volumen al 53 por ciento", ["termux-volume", "music", "8"])  # 40% + 10 = 7.5 pasos -> 8
revisar("baja el volumen 2 veces", "Volumen al 33 por ciento", ["termux-volume", "music", "5"])
revisar("silencio", "Silencio", ["termux-volume", "music", "0"])
revisar("quita el silencio", "Sonido activado", ["termux-volume", "music", "5"])
# apps
revisar("abre WhatsApp", "Abriendo whatsapp", ["am", "start", "-n", "com.whatsapp/.Principal"])
revisar("abre la cámara", "Abriendo la camara", ["am", "start", "-n", "com.sec.android.app.camera/.Principal"])
revisar("abre YouTube Music", "Abriendo youtube music", ["am", "start", "-n", leo.YT_MUSIC + "/.Principal"])
revisar("abre YouTube", "Abriendo youtube", ["am", "start", "-n", "com.google.android.youtube/.Principal"])
revisar("abre ajustes", "Abriendo ajustes", ["am", "start", "-n", "com.android.settings/.Principal"])
revisar("abre la calculadora", "Abriendo la calculadora")
revisar("abre TikTok", "Abriendo tiktok", ["am", "start", "-n", "com.zhiliaoapp.musically/.Principal"])
revisar("abre Duolingo", "Abriendo duolingo", ["am", "start", "-n", "com.duolingo/.Principal"])
revisar("abre Netflix", "No encontré la app netflix")
# linterna, brillo, batería, hora
revisar("prende la linterna", "Linterna encendida", ["termux-torch", "on"])
revisar("apaga la linterna", "Linterna apagada", ["termux-torch", "off"])
revisar("brillo al 30", "Brillo al 30 por ciento", ["termux-brightness", "76"])
revisar("sube el brillo", "Brillo al 60 por ciento", ["termux-brightness", "153"])
revisar("brillo automático", "Brillo automático", ["termux-brightness", "auto"])
revisar("cuánta batería tengo", "Tienes 83 por ciento de batería, y está cargando")
revisar("qué hora es", r"Son las \d+:\d\d de la (?:mañana|tarde|noche)")
revisar("qué día es hoy", r"Hoy es \w+ \d+ de \w+ de \d{4}")
# reloj
revisar("temporizador de 10 minutos", "Temporizador de 10 minutos",
        ["am", "start", "-a", "android.intent.action.SET_TIMER", "--ei", "android.intent.extra.alarm.LENGTH", "600",
         "--es", "android.intent.extra.alarm.MESSAGE", "Leo", "--ez", "android.intent.extra.alarm.SKIP_UI", "true"])
revisar("pon una alarma a las 6 y media de la mañana", "Alarma a las 6:30 de la mañana")
revisar("despiértame a las siete de la tarde", "Alarma a las 7:00 de la noche",
        ["am", "start", "-a", "android.intent.action.SET_ALARM", "--ei", "android.intent.extra.alarm.HOUR", "19",
         "--ei", "android.intent.extra.alarm.MINUTES", "0", "--es", "android.intent.extra.alarm.MESSAGE", "Leo",
         "--ez", "android.intent.extra.alarm.SKIP_UI", "true"])
# cuentas
revisar("cuánto es el 37% de 1200", "El 37 por ciento de 1200 es 444")
revisar("cuánto es 25 por 4", "25 por 4 es 100")
revisar("1200 más el 15%", "1200 más el 15 por ciento es 1380")
# música
revisar("pon Sunflower de Rex Orange County", "Poniendo sunflower de rex orange county",
        ["am", "start", "-a", "android.media.action.MEDIA_PLAY_FROM_SEARCH", "-p", leo.YT_MUSIC,
         "-e", "query", "sunflower de rex orange county"])
revisar("pon música", "Abriendo YouTube Music")
# clima y buenos días
revisar("clima en San Sebastián", "En San Sebastián hay 28 grados y está parcialmente nublado. "
        "Hoy, entre 19 y 31 grados, con 20 por ciento de probabilidad de lluvia")
oidos.append("en comayagua")
revisar("cómo está el clima", r"En Comayagua hay 28 grados.*")
oidos.append("")  # no contesta: Comayagua por defecto
revisar("buenos días", r"Buen(?:os días|as tardes|as noches), señor\. Son las .*")
revisar("cómo te llamas", "Soy Leo, tu asistente, señor")

# IA: sin clave
revisar("qué es un agujero negro", "No tengo clave para la IA")
# IA: con clave falsa; Gemini pide una orden fija y luego responde
with open(os.path.join(leo.CARPETA, "clave.txt"), "w") as f:
    f.write("clave-falsa\n")
enviados = []
respuestas = [
    {"candidates": [{"content": {"role": "model", "parts": [
        {"functionCall": {"name": "orden", "args": {"frase": "baja el brillo"}, "id": "x1"}}]}}]},
    {"candidates": [{"content": {"role": "model", "parts": [{"text": "LISTO"}]}}]},
    {"candidates": [{"content": {"role": "model", "parts": [{"text": "Un **agujero negro** atrapa la luz."}]}}]},
]


def gemini_falso(url, cuerpo=None, cabeceras=None, espera=10):
    if "open-meteo" in url:
        return clima_falso(url)
    enviados.append((url, cabeceras, json.loads(json.dumps(cuerpo))))
    if len(enviados) == 1:  # el primer modelo está lleno: debe probar el de respaldo
        raise leo.urllib.error.HTTPError(url, 503, "lleno", {}, None)
    return respuestas.pop(0)


leo.leer_json = gemini_falso
revisar("me arde la vista", "Brillo al 40 por ciento", ["termux-brightness", "102"])
ok = (leo.MODELOS[0] in enviados[0][0] and leo.MODELOS[1] in enviados[1][0]
      and enviados[1][1]["x-goog-api-key"] == "clave-falsa"
      and enviados[2][2]["contents"][-1]["parts"][0]["functionResponse"]["id"] == "x1"
      and "LISTO" not in j.dicho)
print("OK   " if ok else "FALLA", "IA: respaldo de modelo, clave en cabecera, id de la herramienta, no dice LISTO")
fallos += not ok
revisar("qué es un agujero negro", "Un agujero negro atrapa la luz.")
ok = not any("clave-falsa" in open(os.path.join(leo.CARPETA, "leo.log"), encoding="utf-8").read() for _ in [0])
print("OK   " if ok else "FALLA", "la clave no aparece en leo.log")
fallos += not ok

print("\nTodo bien" if not fallos else f"\n{fallos} fallas")
