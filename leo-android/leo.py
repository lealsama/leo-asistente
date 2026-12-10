#!/data/data/com.termux/files/usr/bin/python
"""Leo para Android (Termux + Termux:API). Se abre con el botón del widget:
escucha una orden, la hace y contesta en voz alta.

  python leo.py                 escucha con el micrófono
  python leo.py "sube el volumen"   prueba una frase escrita

Solo usa Python estándar. La clave de Gemini vive en ~/.leo/clave.txt (nunca en este archivo)."""
import ast
import datetime as dt
import json
import operator
import os
import re
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

NOMBRE = "Leo"
CARPETA = os.path.expanduser("~/.leo")
MODELOS = ["gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.5-flash-lite"]  # igual que la PC
CIUDADES = {"comayagua": {"nombre": "Comayagua", "lat": 14.45577, "lon": -87.63968},
            "san sebastian": {"nombre": "San Sebastián", "lat": 14.24582, "lon": -87.63981}}
CIUDAD_POR_DEFECTO = "comayagua"
YT_MUSIC = "com.google.android.apps.youtube.music"

# nombre que dices -> paquetes posibles (el primero instalado gana). Samsung primero.
APPS = {
    "whatsapp": ["com.whatsapp", "com.whatsapp.w4b"],
    "youtube music": [YT_MUSIC],
    "youtube": ["com.google.android.youtube"],
    "spotify": ["com.spotify.music"],
    "instagram": ["com.instagram.android"],
    "camara": ["com.sec.android.app.camera", "com.android.camera2", "com.google.android.GoogleCamera"],
    "chrome": ["com.android.chrome"],
    "navegador": ["com.sec.android.app.sbrowser", "com.android.chrome"],
    "internet": ["com.sec.android.app.sbrowser", "com.android.chrome"],
    "gmail": ["com.google.android.gm"],
    "correo": ["com.google.android.gm", "com.samsung.android.email.provider"],
    "maps": ["com.google.android.apps.maps"],
    "mapas": ["com.google.android.apps.maps"],
    "ajustes": ["com.android.settings"],
    "configuracion": ["com.android.settings"],
    "calculadora": ["com.sec.android.app.popupcalculator", "com.google.android.calculator"],
    "tiktok": ["com.zhiliaoapp.musically", "com.ss.android.ugc.trill"],
    "discord": ["com.discord"],
    "galeria": ["com.sec.android.gallery3d", "com.google.android.apps.photos"],
    "fotos": ["com.google.android.apps.photos", "com.sec.android.gallery3d"],
    "reloj": ["com.sec.android.app.clockpackage", "com.google.android.deskclock"],
    "calendario": ["com.samsung.android.calendar", "com.google.android.calendar"],
    "notas": ["com.samsung.android.app.notes", "com.google.android.keep"],
    "mis archivos": ["com.sec.android.app.myfiles"],
    "archivos": ["com.sec.android.app.myfiles", "com.google.android.apps.nbu.files"],
    "play store": ["com.android.vending"],
    "tienda": ["com.android.vending", "com.sec.android.app.samsungapps"],
    "facebook": ["com.facebook.katana", "com.facebook.lite"],
    "messenger": ["com.facebook.orca"],
    "telegram": ["org.telegram.messenger"],
    "netflix": ["com.netflix.mediaclient"],
    "twitter": ["com.twitter.android"],
    "x": ["com.twitter.android"],
    "termux": ["com.termux"],
}
SINONIMOS = {"wasap": "whatsapp", "guasap": "whatsapp", "whats": "whatsapp", "insta": "instagram",
             "google maps": "maps", "la camara": "camara", "la calculadora": "calculadora",
             "los ajustes": "ajustes", "configuraciones": "configuracion", "tik tok": "tiktok",
             "you tube music": "youtube music", "you tube": "youtube", "la galeria": "galeria",
             "el reloj": "reloj", "el navegador": "navegador", "el correo": "correo", "las notas": "notas"}


# ---------- Utilidades ----------
def normalizar(texto):
    texto = unicodedata.normalize("NFD", (texto or "").lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^\w% ]+", " ", texto).split())


def log(msg):
    try:
        os.makedirs(CARPETA, exist_ok=True)
        with open(os.path.join(CARPETA, "leo.log"), "a", encoding="utf-8") as f:
            f.write(f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")
    except OSError:
        pass


def ejecutar(cmd, espera=30):
    """Corre un comando (termux-*, am, cmd...) y devuelve lo que escribe. Las pruebas lo reemplazan."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=espera)
        if r.returncode and r.stderr.strip():
            log(f"{cmd[0]} falló: {r.stderr.strip()[:200]}")
        return r.stdout.strip()
    except Exception as e:
        log(f"{cmd[0]} falló: {type(e).__name__}: {e}")
        return ""


def leer_json(url, cuerpo=None, cabeceras=None, espera=10):
    """GET o POST JSON con urllib. Las pruebas lo reemplazan."""
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(url, data=datos, headers=cabeceras or {}, method="POST" if datos else "GET")
    with urllib.request.urlopen(req, timeout=espera) as r:
        return json.load(r)


def leer_estado():
    try:
        with open(os.path.join(CARPETA, "estado.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def guardar_estado(**cambios):
    estado = leer_estado()
    estado.update(cambios)
    os.makedirs(CARPETA, exist_ok=True)
    with open(os.path.join(CARPETA, "estado.json"), "w", encoding="utf-8") as f:
        json.dump(estado, f)


class Leo:
    def __init__(self):
        self.texto = ""      # frase original (con símbolos) para la calculadora
        self.dicho = []      # lo que dijo en esta orden (para la IA)
        self.hablar = True   # False: solo escribe (pruebas, IA capturando)

    def decir(self, texto):
        self.dicho.append(texto)
        print(f"{NOMBRE}: {texto}", flush=True)
        log(f"{NOMBRE}: {texto}")
        if self.hablar:
            ejecutar(["termux-tts-speak", "-l", "es", "-n", "MX", texto], espera=120)

    def escuchar(self):
        """Voz -> texto con el reconocedor de Google del teléfono (idioma del teclado de voz)."""
        lineas = [l for l in ejecutar(["termux-speech-to-text"], espera=40).splitlines() if l.strip()]
        texto = lineas[-1].strip() if lineas else ""
        log(f"Oí: {texto!r}")
        return texto

    def log(self, msg):
        log(msg)


# ---------- Números y cuentas (igual que la PC) ----------
NUMEROS = {
    "cero": 0, "uno": 1, "un": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5,
    "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12,
    "trece": 13, "catorce": 14, "quince": 15, "dieciseis": 16, "diecisiete": 17,
    "dieciocho": 18, "diecinueve": 19, "veinte": 20, "veintiuno": 21, "veintidos": 22,
    "veintitres": 23, "veinticuatro": 24, "veinticinco": 25, "veintiseis": 26,
    "veintisiete": 27, "veintiocho": 28, "veintinueve": 29, "treinta": 30,
    "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80,
    "noventa": 90, "cien": 100, "ciento": 100, "maximo": 100, "minimo": 0,
    "doscientos": 200, "trescientos": 300, "cuatrocientos": 400, "quinientos": 500,
    "seiscientos": 600, "setecientos": 700, "ochocientos": 800, "novecientos": 900,
}
NUM_PALABRA = r"(?:" + "|".join(sorted(set(NUMEROS) - {"un", "una", "uno"} | {"mil"}, key=len, reverse=True)) + r")\b"


def a_numero(texto, tope=100):
    """'setenta y cinco' -> 75, '40' -> 40. None si no entiende."""
    texto = texto.replace("%", " ").replace("por ciento", " ")
    total, vio = 0, False
    for p in texto.split():
        if p.isdigit():
            return min(int(p), tope)
        if p == "mil":
            total, vio = (total or 1) * 1000, True
        elif p in NUMEROS:
            total += NUMEROS[p]
            vio = True
    return min(total, tope) if vio else None


def _numero(texto):
    texto = re.sub(r"^(?:el|la|un|una|de|del)\s+", "", texto.strip())
    if re.fullmatch(r"\d+(?:\.\d+)?", texto):
        return float(texto) if "." in texto else int(texto)
    if not texto or any(p not in NUMEROS and p not in ("mil", "y") for p in texto.split()):
        return None
    return a_numero(texto, tope=10**9)


def _bonito(n):
    n = int(n) if float(n).is_integer() else round(n, 2)
    return str(n).replace(".", " punto ")


def _porcentaje(j, t):
    m = re.fullmatch(r"(?:el )?(.+?) por ciento (?:de|del) (.+)", t)
    if m:
        p, base = _numero(m.group(1)), _numero(m.group(2))
        if p is not None and base is not None:
            j.decir(f"El {_bonito(p)} por ciento de {_bonito(base)} es {_bonito(p * base / 100)}")
            return True
    m = re.fullmatch(r"(.+?) (mas|menos) (?:el |un )?(.+?) por ciento", t)
    if m:
        base, p = _numero(m.group(1)), _numero(m.group(3))
        if p is not None and base is not None:
            r = base * (1 + p / 100) if m.group(2) == "mas" else base * (1 - p / 100)
            signo = "más" if m.group(2) == "mas" else "menos"
            j.decir(f"{_bonito(base)} {signo} el {_bonito(p)} por ciento es {_bonito(r)}")
            return True
    return False


def calcular(j, m):
    """'cuánto es 25 por 4', '100 entre 8', 'el 37% de 1200'."""
    crudo = (j.texto or m.string).lower().strip().rstrip(".?!")
    crudo = crudo.replace("×", " por ").replace("÷", " entre ").replace("*", " por ").replace("/", " entre ") \
        .replace("+", " mas ").replace("%", " por ciento ").replace(",", ".")
    t = normalizar(re.sub(r"(?<=\d)\s*-\s*(?=\d)", " menos ", crudo).replace(".", " punto "))
    t = re.sub(r"(\d+) punto (\d+)", r"\1.\2", t)
    t = re.sub(r"^.*?\b(?:cuanto es|cuantos son|cuanto da|calcula|cuanto)\b", "", t)
    t = re.sub(r"\bporciento\b", "por ciento", t)
    t = " ".join(re.sub(r"\b(?:lempiras?|lps|pesos|dolares|euros)\b", " ", t).split())
    if _porcentaje(j, t):
        return
    for pat, op in [(r"\b(?:multiplicado por|por|x|veces)\b", "*"),
                    (r"\b(?:dividido entre|dividido por|dividido|entre)\b", "/"),
                    (r"\b(?:mas|sumado a)\b", "+"), (r"\b(?:menos|restado)\b", "-")]:
        t = re.sub(pat, f" {op} ", t)
    partes = []
    for trozo in re.split(r"\s*([*/+-])\s*", t.strip()):
        if trozo in "*/+-" and trozo:
            partes.append(trozo)
        elif trozo.strip():
            n = trozo.strip() if re.fullmatch(r"\d+(?:\.\d+)?", trozo.strip()) else a_numero(trozo, tope=10**9)
            if n is None:
                j.decir("No entendí la cuenta")
                return
            partes.append(str(n))
    expr = " ".join(partes)
    permitidos = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

    def evaluar(nodo):
        if isinstance(nodo, ast.Constant) and isinstance(nodo.value, (int, float)):
            return nodo.value
        if isinstance(nodo, ast.BinOp) and type(nodo.op) in permitidos:
            return permitidos[type(nodo.op)](evaluar(nodo.left), evaluar(nodo.right))
        if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, ast.USub):
            return -evaluar(nodo.operand)
        raise ValueError(expr)

    try:
        r = evaluar(ast.parse(expr, mode="eval").body)
    except ZeroDivisionError:
        j.decir("No se puede dividir entre cero")
        return
    except Exception:
        j.decir("No entendí la cuenta")
        return
    r = int(r) if float(r).is_integer() else round(r, 4)
    dicho = expr.replace("*", "por").replace("/", "entre").replace("+", "más").replace("-", "menos")
    j.decir(f"{dicho} es {str(r).replace('.', ' punto ').replace('-', 'menos ')}")


# ---------- Volumen (música) ----------
def _volumen():
    """(nivel, máximo) del volumen de música."""
    try:
        for s in json.loads(ejecutar(["termux-volume"]) or "[]"):
            if s.get("stream") == "music":
                return int(s["volume"]), int(s["max_volume"]) or 15
    except (ValueError, KeyError, TypeError):
        pass
    return 7, 15


def _poner_volumen(j, pct, hablar=True):
    _, tope = _volumen()
    pct = max(0, min(100, pct))
    nivel = round(pct * tope / 100)
    ejecutar(["termux-volume", "music", str(nivel)])
    real = round(nivel * 100 / tope)
    if hablar:
        j.decir(f"Volumen al {real} por ciento")
    return real


def veces_y_paso(texto):
    veces = 1
    mv = re.search(r"(\S+) (?:veces|vez)\b", texto)
    if mv:
        veces = a_numero(mv.group(1)) or 1
        texto = texto[:mv.start()] + texto[mv.end():]
    resto = re.sub(r"\bun[oa]?\b|\bpoco\b", " ", texto)
    paso = a_numero(resto) or 10
    return max(1, min(veces, 10)), max(1, min(paso, 100))


def _cambiar_volumen(j, m, signo):
    veces, paso = veces_y_paso(m.string)
    nivel, tope = _volumen()
    _poner_volumen(j, round(nivel * 100 / tope) + signo * paso * veces)


def subir_volumen(j, m):
    _cambiar_volumen(j, m, +1)


def bajar_volumen(j, m):
    _cambiar_volumen(j, m, -1)


def volumen_a(j, m):
    n = a_numero(m.group("n") or "")
    if n is None:
        j.decir("No entendí el número")
    else:
        _poner_volumen(j, n)


def silencio(j, m):
    nivel, tope = _volumen()
    if nivel:
        guardar_estado(volumen_antes=nivel)
    ejecutar(["termux-volume", "music", "0"])
    j.decir("Silencio")


def quitar_silencio(j, m):
    _, tope = _volumen()
    nivel = leer_estado().get("volumen_antes") or tope // 2
    ejecutar(["termux-volume", "music", str(nivel)])
    j.decir("Sonido activado")


# ---------- Brillo y linterna ----------
def _brillo():
    """Brillo de 0 a 100 (Android guarda 0-255)."""
    valor = ejecutar(["settings", "get", "system", "screen_brightness"])
    return round(int(valor) * 100 / 255) if valor.isdigit() else 50


def _poner_brillo(j, pct):
    pct = max(1, min(100, pct))
    ejecutar(["termux-brightness", str(round(pct * 255 / 100))])
    j.decir(f"Brillo al {pct} por ciento")


def brillo_a(j, m):
    if re.search(r"\bauto", m.string):
        ejecutar(["termux-brightness", "auto"])
        j.decir("Brillo automático")
        return
    n = a_numero(m.group("n") or "")
    if n is None:
        j.decir("No entendí el número")
    else:
        _poner_brillo(j, n)


def subir_brillo(j, m):
    veces, paso = veces_y_paso(m.string)
    _poner_brillo(j, _brillo() + paso * veces)


def bajar_brillo(j, m):
    veces, paso = veces_y_paso(m.string)
    _poner_brillo(j, _brillo() - paso * veces)


def linterna(j, m):
    apagar = bool(re.search(r"\b(?:apaga|apagar|quita|desactiva)\b", m.string))
    ejecutar(["termux-torch", "off" if apagar else "on"])
    j.decir("Linterna apagada" if apagar else "Linterna encendida")


# ---------- Batería, hora y fecha ----------
def bateria(j, m):
    try:
        b = json.loads(ejecutar(["termux-battery-status"]) or "{}")
        frase = f"Tienes {b['percentage']} por ciento de batería"
    except (ValueError, KeyError):
        j.decir("No pude leer la batería")
        return
    if b.get("status") == "CHARGING":
        frase += ", y está cargando"
    elif b.get("status") == "FULL":
        frase += ", carga completa"
    j.decir(frase)


DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]


def _hora_dicha(t):
    h = t.hour % 12 or 12
    parte = "de la mañana" if t.hour < 12 else "de la tarde" if t.hour < 19 else "de la noche"
    return f"{h}:{t.minute:02d} {parte}"


def hora(j, m):
    j.decir(f"Son las {_hora_dicha(dt.datetime.now())}")


def fecha(j, m):
    hoy = dt.datetime.now()
    j.decir(f"Hoy es {DIAS[hoy.weekday()]} {hoy.day} de {MESES[hoy.month - 1]} de {hoy.year}")


# ---------- Temporizador y alarma (app Reloj) ----------
def duracion(texto):
    seg = 0
    for num, uni in re.findall(r"(\d+|[a-z]+(?: y [a-z]+)?) (hora|minuto|segundo)s?\b", texto):
        n = a_numero(num, tope=100000)
        if n is not None:
            seg += n * {"hora": 3600, "minuto": 60, "segundo": 1}[uni]
    if re.search(r"\bmedia hora\b", texto) or re.search(r"\bhoras? y media\b", texto):
        seg += 1800
    return seg


def _decir_tiempo(seg):
    h, resto = divmod(seg, 3600)
    mi, s = divmod(resto, 60)
    partes = [f"{h} hora{'s' * (h != 1)}" if h else "", f"{mi} minuto{'s' * (mi != 1)}" if mi else "",
              f"{s} segundo{'s' * (s != 1)}" if s else ""]
    return " y ".join(p for p in partes if p)


def temporizador(j, m):
    seg = duracion(m.string)
    if not seg:
        j.decir("¿De cuánto tiempo? Por ejemplo: temporizador de 10 minutos")
        return
    ejecutar(["am", "start", "-a", "android.intent.action.SET_TIMER",
              "--ei", "android.intent.extra.alarm.LENGTH", str(seg),
              "--es", "android.intent.extra.alarm.MESSAGE", NOMBRE,
              "--ez", "android.intent.extra.alarm.SKIP_UI", "true"])
    j.decir(f"Temporizador de {_decir_tiempo(seg)}")


def hora_de(texto):
    """'a las 6 y media de la tarde' -> (18, 30); None si no hay hora."""
    m = re.search(r"\ba las? (\d{1,2}|[a-z]+)(?::(\d{2})| y (media|cuarto)| con (\d{1,2}|[a-z]+))?"
                  r"(?: (?:de la |del )?(manana|tarde|noche|madrugada|am|pm|mediodia))?", texto)
    if not m:
        return None
    h = a_numero(m.group(1), tope=24)
    if h is None or h > 23:
        return None
    mi = int(m.group(2)) if m.group(2) else {"media": 30, "cuarto": 15}.get(m.group(3), 0)
    if m.group(4):
        mi = a_numero(m.group(4), tope=59) or 0
    if m.group(5) in ("tarde", "noche", "pm") and h < 12:
        h += 12
    return h, min(mi, 59)


def alarma(j, m):
    cuando = hora_de(m.string)
    if not cuando:
        j.decir("¿A qué hora? Por ejemplo: alarma a las 6 de la mañana")
        return
    h, mi = cuando
    ejecutar(["am", "start", "-a", "android.intent.action.SET_ALARM",
              "--ei", "android.intent.extra.alarm.HOUR", str(h),
              "--ei", "android.intent.extra.alarm.MINUTES", str(mi),
              "--es", "android.intent.extra.alarm.MESSAGE", NOMBRE,
              "--ez", "android.intent.extra.alarm.SKIP_UI", "true"])
    j.decir(f"Alarma a las {_hora_dicha(dt.datetime(2000, 1, 1, h, mi))}")


# ---------- Abrir apps ----------
_instalados = None


def instalados():
    global _instalados
    if _instalados is None:
        _instalados = [l.split(":", 1)[1].strip() for l in ejecutar(["pm", "list", "packages"]).splitlines()
                       if l.startswith("package:")]
    return _instalados


def buscar_app(nombre):
    """'whatsapp' -> 'com.whatsapp'. Primero el mapa; si no, un paquete que contenga el nombre."""
    nombre = SINONIMOS.get(nombre, nombre)
    nombre = re.sub(r"^(?:el|la|los|las|mi|mis) ", "", nombre)
    nombre = SINONIMOS.get(nombre, nombre)
    lista = instalados()
    for paquete in APPS.get(nombre, []):
        if paquete in lista:
            return paquete
    junto = nombre.replace(" ", "")
    if len(junto) >= 3:
        # shortcut: busca por el nombre del paquete (Android no da la etiqueta sin root); agrega a APPS si falla
        parecidos = [p for p in lista if junto in p.lower().replace("_", "")]
        if parecidos:
            return min(parecidos, key=len)
    return None


def lanzar(paquete):
    salida = ejecutar(["cmd", "package", "resolve-activity", "--brief", "-c",
                       "android.intent.category.LAUNCHER", paquete])
    actividad = next((l.strip() for l in reversed(salida.splitlines()) if "/" in l), None)
    if actividad:
        ejecutar(["am", "start", "-n", actividad])
    else:
        ejecutar(["monkey", "-p", paquete, "-c", "android.intent.category.LAUNCHER", "1"])


def abrir_app(j, m):
    nombre = m.group("app").strip()
    paquete = buscar_app(nombre)
    if not paquete:
        j.decir(f"No encontré la app {nombre}")
        return
    lanzar(paquete)
    j.decir(f"Abriendo {nombre}")


# ---------- Música (YouTube Music) ----------
GENERICO = {"", "algo", "musica", "una cancion", "cancion", "algo de musica", "de", "la"}


def musica(j, m):
    q = re.sub(r"^(?:la |una |el )?(?:cancion|musica|tema)\b(?: de)?\s*", "", (m.group("q") or "").strip())
    q = re.sub(r"\s+en (?:youtube|you tube)(?: music)?$", "", q).strip()
    if q in GENERICO:
        lanzar(YT_MUSIC)
        j.decir("Abriendo YouTube Music")
        return
    # la app busca y pone la canción (lo mismo que hace el Asistente de Google)
    ejecutar(["am", "start", "-a", "android.media.action.MEDIA_PLAY_FROM_SEARCH", "-p", YT_MUSIC,
              "-e", "query", q])
    j.decir(f"Poniendo {q}")


# ---------- Clima y buenos días (Open-Meteo, gratis) ----------
CODIGOS_CLIMA = [(0, "despejado"), (2, "parcialmente nublado"), (3, "nublado"), (48, "con niebla"),
                 (57, "lloviznando"), (67, "lloviendo"), (77, "nevando"), (82, "con aguaceros"),
                 (99, "con tormenta")]


def ciudad_en(texto):
    t = normalizar(texto)
    return next((c for c in CIUDADES if c in t), None)


def preguntar_ciudad(j):
    j.decir(f"¿Estás en {' o en '.join(c['nombre'] for c in CIUDADES.values())}?")
    return ciudad_en(j.escuchar()) or CIUDAD_POR_DEFECTO


def texto_clima(clave):
    c = CIUDADES[clave]
    url = (f"https://api.open-meteo.com/v1/forecast?latitude={c['lat']}&longitude={c['lon']}"
           "&current=temperature_2m,weather_code&daily=temperature_2m_max,temperature_2m_min,"
           "precipitation_probability_max&timezone=auto&forecast_days=1")
    try:
        d = leer_json(url, espera=8)
    except Exception as e:
        log(f"Clima falló ({type(e).__name__}: {e})")
        return None
    ahora, dia = d["current"], d["daily"]
    cielo = next(n for tope, n in CODIGOS_CLIMA if ahora["weather_code"] <= tope)
    frase = (f"En {c['nombre']} hay {round(ahora['temperature_2m'])} grados y está {cielo}. "
             f"Hoy, entre {round(dia['temperature_2m_min'][0])} y {round(dia['temperature_2m_max'][0])} grados")
    lluvia = dia.get("precipitation_probability_max", [None])[0]
    return frase + (f", con {lluvia} por ciento de probabilidad de lluvia" if lluvia else "")


def clima(j, m):
    j.decir(texto_clima(ciudad_en(m.string) or preguntar_ciudad(j)) or "No pude ver el clima ahora")


def buenos_dias(j, m):
    ahora = dt.datetime.now()
    saludo = "Buenos días" if ahora.hour < 12 else "Buenas tardes" if ahora.hour < 19 else "Buenas noches"
    j.decir(f"{saludo}, señor. Son las {_hora_dicha(ahora)} del {DIAS[ahora.weekday()]} "
            f"{ahora.day} de {MESES[ahora.month - 1]}")
    frase = texto_clima(ciudad_en(m.string) or preguntar_ciudad(j))
    if frase:
        j.decir(frase)
    bateria(j, m)


def quien_eres(j, m):
    j.decir(f"Soy {NOMBRE}, tu asistente, señor")


# ---------- Tabla de órdenes (la primera que encaja gana) ----------
VOL = r"(?:el )?(?:volumen|sonido)"
ORDENES = [
    (r"^(?:buenos dias|buen dia|buenas tardes|buenas noches)\b", buenos_dias),
    (r"\b(?:clima|temperatura|que tiempo hace|va a llover|llovera|esta lloviendo)\b", clima),
    (r"\b(?:alarma|despiertame|despertador)\b", alarma),
    (r"\b(?:temporizador|cronometro|timer)\b", temporizador),
    (r"\blinterna\b|\bluz del (?:telefono|celular)\b|\bflash\b", linterna),
    (r"\bbateria\b|\bcarga (?:tengo|tiene|queda)\b", bateria),
    (r"\bque hora\b|\bla hora\b", hora),
    (r"\bque (?:dia|fecha)\b|\bfecha de hoy\b|\ba cuantos estamos\b", fecha),
    (r"\bcomo te llamas\b|\bquien eres\b|\btu nombre\b", quien_eres),
    (r"^(?:cuanto|cuantos|calcula)\b|\d+ (?:por(?! ?ciento)|x|entre|dividido|mas|menos|multiplicado) (?:\d|[a-z])|"
     rf"(?:%| por ?ciento) (?:de|del) (?:\d|{NUM_PALABRA})|(?:\d|\b{NUM_PALABRA}) (?:mas|menos) (?:el |un )?\S+(?:%| por ?ciento)",
     calcular),
    (r"\bbrillo (?:al|a|en) (?P<n>.+)|\bbrillo automatico\b", brillo_a),
    (r"\b(?:baja|bajale|reduce|menos)\b.*\bbrillo\b", bajar_brillo),
    (r"\b(?:sube|subele|aumenta|mas)\b.*\bbrillo\b", subir_brillo),
    (rf"\b(?:quita|quitale|desactiva) (?:el )?silencio\b|\bactiva {VOL}\b", quitar_silencio),
    (rf"^(?:silencio|silencia|mutea)\b|\bsilencia (?:el )?(?:telefono|celular)\b|\bsin {VOL}\b", silencio),
    (rf"{VOL} (?:al|a|en) (?P<n>.+)", volumen_a),
    (rf"\b(?:baja|bajale|reduce)\b.*{VOL}|\bmas bajo\b", bajar_volumen),
    (rf"\b(?:sube|subele|aumenta)\b.*{VOL}|\bmas (?:alto|fuerte)\b", subir_volumen),
    (r"^(?:abre|abrir|abreme|inicia|lanza|entra a|ve a) (?:la app (?:de )?|la aplicacion (?:de )?)?(?P<app>.+)$",
     abrir_app),
    (r"^(?:pon|ponme|reproduce|toca|tocame|quiero escuchar)\b ?(?P<q>.*)$", musica),
]


def rutas(j, orden):
    """Corre la primera orden fija que encaja. True si hubo una."""
    for patron, accion in ORDENES:
        m = re.search(patron, orden)
        if m:
            log(f"Orden: {orden!r} -> {accion.__name__}")
            try:
                accion(j, m)
            except Exception as e:
                log(f"Falló {accion.__name__}: {type(e).__name__}: {e}")
                j.decir("Algo falló con esa orden")
            return True
    return False


# ---------- IA (Gemini) si ninguna orden fija encaja ----------
SISTEMA = (
    f"Te llamas {NOMBRE}: eres un asistente de voz en un teléfono Samsung Galaxy S22 Ultra. "
    "Hablas español de México y le dices 'señor' al usuario.\n"
    "Tus respuestas se leen en voz alta: máximo 2 frases cortas, sin listas, sin emojis, sin markdown.\n"
    "Para actuar en el teléfono usa SOLO la herramienta 'orden' con una frase simple como: "
    "'sube el volumen', 'volumen al 40', 'silencio', 'brillo al 30', 'baja el brillo', 'prende la linterna', "
    "'apaga la linterna', 'bateria', 'que hora es', 'temporizador de 5 minutos', "
    "'alarma a las 6 y media de la manana', 'abre whatsapp', 'pon <cancion> en youtube music', "
    "'clima en comayagua', 'cuanto es 25 por 4'. No puedes llamar, mandar mensajes ni pagar.\n"
    "La herramienta ya dice en voz alta su resultado: después no lo repitas; responde LISTO."
)
HERRAMIENTA = {"name": "orden",
               "description": "Hace una orden fija del teléfono a partir de una frase corta en español.",
               "parameters": {"type": "object", "properties": {"frase": {"type": "string"}}, "required": ["frase"]}}


def leer_clave():
    clave = os.environ.get("GEMINI_API_KEY", "").strip()
    if not clave:
        try:
            with open(os.path.join(CARPETA, "clave.txt"), encoding="utf-8-sig") as f:
                clave = f.readline().strip()
        except OSError:
            pass
    return clave


def gemini(cuerpo, clave):
    """POST a Gemini; si un modelo está lleno (429/500/503) o tarda, prueba el siguiente."""
    for i, modelo in enumerate(MODELOS):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
        try:
            return leer_json(url, cuerpo, {"Content-Type": "application/json", "x-goog-api-key": clave}, espera=20)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 503) and i + 1 < len(MODELOS):
                log(f"Gemini {modelo} ocupado ({e.code}); pruebo {MODELOS[i + 1]}")
                continue
            raise RuntimeError(f"Gemini HTTP {e.code}") from None
        except TimeoutError:
            if i + 1 < len(MODELOS):
                log(f"Gemini {modelo} tardó; pruebo {MODELOS[i + 1]}")
                continue
            raise


def preguntar_ia(j, texto):
    clave = leer_clave()
    if not clave:
        j.decir("No tengo clave para la IA")
        return
    ahora = dt.datetime.now()
    contenidos = [{"role": "user", "parts": [{"text": f"[Ahora: {DIAS[ahora.weekday()]} {ahora:%d/%m/%Y %H:%M}] {texto}"}]}]
    try:
        for _ in range(4):
            r = gemini({"systemInstruction": {"parts": [{"text": SISTEMA}]}, "contents": contenidos,
                        "tools": [{"functionDeclarations": [HERRAMIENTA]}],
                        "generationConfig": {"maxOutputTokens": 512}}, clave)
            contenido = ((r.get("candidates") or [{}])[0].get("content") or {"role": "model", "parts": []})
            partes = contenido.get("parts", [])
            llamadas = [p["functionCall"] for p in partes if "functionCall" in p]
            if not llamadas:
                respuesta = re.sub(r"[*_#`]+", "", " ".join(p.get("text", "") for p in partes)).strip()
                if respuesta and respuesta.upper().rstrip(".") != "LISTO":
                    j.decir(respuesta)
                return
            contenidos.append(contenido)  # tal cual: Gemini pide sus firmas de vuelta
            respuestas = []
            for c in llamadas:
                frase = normalizar((c.get("args") or {}).get("frase", ""))
                antes = len(j.dicho)
                hecho = rutas(j, frase)  # solo órdenes fijas: la IA no puede correr nada más
                dicho = " / ".join(j.dicho[antes:])
                fr = {"name": "orden", "response": {"resultado": (f"Hecho. Dijiste: {dicho}" if dicho else "Hecho")
                                                    if hecho else "No existe esa orden"}}
                if c.get("id"):
                    fr["id"] = c["id"]
                respuestas.append({"functionResponse": fr})
            contenidos.append({"role": "user", "parts": respuestas})
    except Exception as e:
        log(f"IA falló: {type(e).__name__}: {e}")
        j.decir("No pude hablar con la IA")


# ---------- Principal ----------
def procesar(j, texto):
    j.texto = texto
    orden = re.sub(rf"^(?:oye |hola |hey )?{NOMBRE.lower()}\b ?", "", normalizar(texto))
    if not orden:
        j.decir("Dígame, señor")
        orden = normalizar(j.escuchar())
        j.texto = orden
        if not orden:
            return
    if not rutas(j, orden):
        preguntar_ia(j, texto)


def main():
    j = Leo()
    if len(sys.argv) > 1:
        procesar(j, " ".join(sys.argv[1:]))
        return
    texto = j.escuchar()
    if not texto:
        j.decir("No te oí, señor")
        return
    procesar(j, texto)


if __name__ == "__main__":
    main()
