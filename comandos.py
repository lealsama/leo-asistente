"""Tabla de órdenes de Jarvis-Leonel.

Para agregar una orden:
  1. Escribe una función  def mi_accion(j, m): ...  (j = Jarvis, m = resultado del regex).
     Usa j.decir("texto") para responder y return False si Jarvis debe cerrarse.
  2. Agrega una línea a ORDENES:  (r"patrón regex", mi_accion)
El texto llega en minúsculas y sin tildes. La primera fila que coincide gana.
"""
import ctypes
import difflib
import os
import re
import unicodedata
import subprocess
import webbrowser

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


def a_numero(texto, tope=100):
    """'setenta y cinco' -> 75, '40' -> 40. None si no entiende."""
    texto = texto.replace("%", " ").replace("por ciento", " ")
    total, vio = 0, False
    for p in texto.split():
        if p.isdigit():
            return min(int(p), tope)
        if p == "mil":  # "dos mil trescientos" -> 2300
            total, vio = (total or 1) * 1000, True
        elif p in NUMEROS:
            total += NUMEROS[p]
            vio = True
    return min(total, tope) if vio else None


def _bip():
    try:
        import winsound
        winsound.Beep(1000, 110)
    except Exception:
        pass


# ---------- Teclas ----------
VK = {"ctrl": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B, "printscreen": 0x2C,
      "playpause": 0xB3, "next": 0xB0, "prev": 0xB1}
VK.update({f"f{i}": 0x6F + i for i in range(1, 25)})
EXTENDIDAS = {0x5B, 0x2C, 0xB3, 0xB0, 0xB1}


def teclas(combo):
    """'ctrl+shift+f9' -> presiona y suelta esa combinación."""
    codigos = [VK.get(k) or ord(k.upper()) for k in combo.lower().replace(" ", "").split("+")]
    kb = ctypes.windll.user32.keybd_event
    for c in codigos:
        kb(c, 0, 1 if c in EXTENDIDAS else 0, 0)
    for c in reversed(codigos):
        kb(c, 0, (1 if c in EXTENDIDAS else 0) | 2, 0)


# ---------- Multimedia ----------
def pausa(j, m):
    teclas("playpause")
    j.log("Tecla play/pausa")


def siguiente(j, m):
    teclas("next")
    j.log("Tecla siguiente")


def anterior(j, m):
    teclas("prev")
    j.log("Tecla anterior")


def que_suena(j, m):
    """Lee la canción de los controles multimedia de Windows (YouTube Music, Spotify...)."""
    import asyncio

    async def leer():
        from winrt.windows.media.control import \
            GlobalSystemMediaTransportControlsSessionManager as Gestor
        s = (await Gestor.request_async()).get_current_session()
        if not s:
            return None
        p = await s.try_get_media_properties_async()
        return p.title, p.artist

    try:
        r = asyncio.run(leer())
    except Exception as e:
        j.log(f"No pude leer la canción: {e}")
        r = None
    if not r or not r[0]:
        j.decir("No está sonando nada")
    else:
        j.decir(f"Suena {r[0]}" + (f" de {r[1]}" if r[1] else ""))


# ---------- Salida de audio ----------
TIPOS_SALIDA = {
    "audifonos": ["auricular", "headphone", "headset", "tws", "wave", "buds"],
    "auriculares": ["auricular", "headphone", "headset", "tws", "wave", "buds"],
    "cascos": ["auricular", "headphone", "headset"],
    "bocinas": ["speaker", "altavoz"], "parlantes": ["speaker", "altavoz"],
    "altavoces": ["speaker", "altavoz"], "laptop": ["speaker", "altavoz"],
    "computadora": ["speaker", "altavoz"], "tele": ["tv", "nvidia"], "television": ["tv", "nvidia"],
}


def salida_audio(j, m):
    from pycaw.pycaw import AudioUtilities
    from pycaw.constants import ERole
    pedido = _normal(m.group("disp") or m.group("disp2") or "")
    pedido = re.sub(r"^(?:los|las|el|la|mis?) ", "", pedido)
    salidas = [d for d in AudioUtilities.GetAllDevices()
               if d.id.startswith("{0.0.0.") and "Active" in str(d.state)]
    if not salidas:
        j.decir("No hay salidas de audio conectadas")
        return
    actual = AudioUtilities.GetSpeakers().id
    if not pedido:  # "cambia la salida": la siguiente conectada
        ids = [d.id for d in salidas]
        elegido = salidas[(ids.index(actual) + 1) % len(salidas)] if actual in ids else salidas[0]
    else:
        claves = TIPOS_SALIDA.get(pedido) or [pedido]
        elegido = next((d for d in salidas if any(k in _normal(d.FriendlyName) for k in claves)), None)
        if not elegido:
            j.decir(f"No encuentro {pedido} conectados")
            return
    for rol in (ERole.eConsole, ERole.eMultimedia, ERole.eCommunications):
        AudioUtilities.SetDefaultDevice(elegido.id, [rol])
    corto = re.sub(r" *\(.*", "", elegido.FriendlyName)
    j.decir(f"Sonido por {corto}")


# ---------- Ventanas y PC ----------
PROTEGIDOS = {"system", "csrss", "winlogon", "services", "lsass", "svchost", "smss", "wininit", "dwm",
              "explorer", "python", "pythonw", "fontdrvhost", "sihost", "ctfmon", "runtimebroker",
              "searchhost", "startmenuexperiencehost", "textinputhost", "shellexperiencehost",
              "audiodg", "registry", "memcompression", "taskhostw", "conhost", "kirocrew"}


def cerrar_programa(j, m):
    """Finalizar tarea: mata los procesos con ese nombre; si no hay, cierra la ventana con ese título."""
    import psutil
    nombre = _normal(re.sub(r"\b(?:por favor|porfa)\b", "", m.group("prog")))
    if not nombre:
        return
    yo = {os.getpid(), os.getppid()}
    matar = []
    for p in psutil.process_iter(["pid", "name"]):
        base = _normal((p.info["name"] or "").rsplit(".", 1)[0])
        if not base or base.replace(" ", "") in PROTEGIDOS or p.info["pid"] in yo:
            continue
        b, n = base.replace(" ", ""), nombre.replace(" ", "")
        if b == n or (len(n) >= 4 and (b.startswith(n) or n.startswith(b) and len(b) >= 4)) \
                or difflib.SequenceMatcher(None, b, n).ratio() >= 0.85:
            matar.append(p)
    if matar:
        for p in matar:
            try:
                p.kill()
            except Exception:
                pass
        j.log(f"Finalizar tarea: {sorted({p.info['name'] for p in matar})}")
        j.decir(f"Cerré {nombre}")
        return
    # ej. "cierra youtube music": vive dentro de Brave, se cierra su ventana
    import win32gui
    import win32con
    ventanas = []
    win32gui.EnumWindows(lambda h, _: ventanas.append(h) if win32gui.IsWindowVisible(h)
                         and nombre in _normal(win32gui.GetWindowText(h)) else None, None)
    for h in ventanas:
        win32gui.PostMessage(h, win32con.WM_CLOSE, 0, 0)
    j.decir(f"Cerré {nombre}" if ventanas else f"{nombre} no está abierto")


def minimizar_todo(j, m):
    import win32com.client
    win32com.client.Dispatch("Shell.Application").MinimizeAll()
    j.log("Minimizar todo")


def captura(j, m):
    teclas("win+printscreen")  # Windows la guarda en Imágenes\Capturas de pantalla
    j.decir("Captura guardada en Imágenes")


def bloquear(j, m):
    j.decir("Bloqueando")
    ctypes.windll.user32.LockWorkStation()


def confirmar(j, pregunta):
    """Pregunta y escucha sí/no por voz. Sin micrófono (modo texto) responde no."""
    if not j.escuchar_orden:
        j.decir("Eso necesita que me lo confirmes por voz")
        return False
    j.decir(pregunta)
    r = _normal(j.reconocer_google(j.escuchar_orden()) or "")
    j.log(f"Confirmación: {r!r}")
    return bool(re.search(r"\b(?:si|claro|dale|confirmo|hazlo|adelante|ok|okay|va)\b", r)) \
        and not re.search(r"\bno\b", r)


def reiniciar_pc(j, m):
    if not confirmar(j, "¿Seguro que reinicio la PC? Di sí o no"):
        j.decir("Cancelado")
        return
    if j.simular:
        j.log("SIMULADO: shutdown /r /t 10")
        return
    j.decir("Reiniciando en 10 segundos")
    subprocess.run(["shutdown", "/r", "/t", "10"], creationflags=subprocess.CREATE_NO_WINDOW)


# ---------- Brillo (WMI, pantalla de laptop) ----------
def _wmi():
    import win32com.client
    return win32com.client.GetObject(r"winmgmts:\\.\root\WMI")


def _brillo_actual():
    return int(list(_wmi().InstancesOf("WmiMonitorBrightness"))[0].CurrentBrightness)


def _poner_brillo(j, nivel, hablar=True):
    nivel = max(0, min(100, nivel))
    for mon in _wmi().InstancesOf("WmiMonitorBrightnessMethods"):
        param = mon.Methods_("WmiSetBrightness").InParameters.SpawnInstance_()
        param.Properties_("Timeout").Value = 1
        param.Properties_("Brightness").Value = nivel
        mon.ExecMethod_("WmiSetBrightness", param)
    if hablar:
        j.decir(f"Brillo al {nivel} por ciento")
    return nivel


def _cambiar_brillo(j, m, signo):
    try:
        veces, paso = veces_y_paso(m.string)
        nivel = _brillo_actual()
        for _ in range(veces):
            nivel = _poner_brillo(j, nivel + signo * paso, hablar=False)
        j.decir(f"Brillo al {nivel} por ciento")
    except Exception as e:
        j.log(f"Brillo: {e}")
        j.decir("No puedo cambiar el brillo de esta pantalla")


def subir_brillo(j, m):
    _cambiar_brillo(j, m, +1)


def bajar_brillo(j, m):
    _cambiar_brillo(j, m, -1)


def brillo_a(j, m):
    n = a_numero(m.group("n") or m.group("n2"))
    if n is None:
        j.decir("No entendí el número")
        return
    try:
        _poner_brillo(j, n)
    except Exception as e:
        j.log(f"Brillo: {e}")
        j.decir("No puedo cambiar el brillo de esta pantalla")


# ---------- Calculadora ----------
def _numero(texto):
    """'1200' / '12.5' / 'mil doscientos' -> número; None si no lo es."""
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
    """'el 37 por ciento de 1200' -> 444; '1200 mas el 15 por ciento' -> 1380. True si era porcentaje."""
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
    """'cuánto es 25 por 4', '100 entre 8', '3 más 2 por 5' -> lo dice."""
    import ast
    import operator
    crudo = (getattr(j, "texto", "") or m.string).lower().strip().rstrip(".?!")
    # símbolos que Google escribe (normalizar los borra)
    crudo = crudo.replace("×", " por ").replace("÷", " entre ").replace("*", " por ").replace("/", " entre ") \
        .replace("+", " mas ").replace("%", " por ciento ").replace(",", ".")
    t = _normal(re.sub(r"(?<=\d)\s*-\s*(?=\d)", " menos ", crudo).replace(".", " punto "))
    t = re.sub(r"(\d+) punto (\d+)", r"\1.\2", t)
    t = re.sub(r"^.*?\b(?:cuanto es|cuantos son|cuanto da|calcula|cuanto)\b", "", t)
    t = re.sub(r"\bporciento\b", "por ciento", t)
    t = " ".join(re.sub(r"\b(?:lempiras?|lps|pesos|dolares|euros)\b", " ", t).split())
    if _porcentaje(j, t):
        return
    ops = [(r"\b(?:multiplicado por|por|x|veces)\b", "*"), (r"\b(?:dividido entre|dividido por|dividido|entre)\b", "/"),
           (r"\b(?:mas|sumado a)\b", "+"), (r"\b(?:menos|restado)\b", "-")]
    for pat, op in ops:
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
    j.log(f"Cuenta: {expr} = {r}")
    j.decir(f"{dicho} es {str(r).replace('.', ' punto ').replace('-', 'menos ')}")


# ---------- Temporizador y recordatorios ----------
def duracion(texto):
    """'10 minutos' -> 600, 'una hora y media' -> 5400, 'media hora' -> 1800. 0 si no hay."""
    seg = 0
    unidades = {"hora": 3600, "minuto": 60, "segundo": 1}
    for num, uni in re.findall(r"(\d+|[a-z]+(?: y [a-z]+)?) (hora|minuto|segundo)s?\b", texto):
        n = a_numero(num, tope=100000)
        if n is not None:
            seg += n * unidades[uni]
    if re.search(r"\bmedia hora\b", texto):
        seg += 1800
    if re.search(r"\b(?:hora|horas) y media\b", texto):
        seg += 1800
    return seg


def _decir_tiempo(seg):
    h, resto = divmod(seg, 3600)
    mi, s = divmod(resto, 60)
    partes = [f"{h} hora{'s' * (h != 1)}" if h else "", f"{mi} minuto{'s' * (mi != 1)}" if mi else "",
              f"{s} segundo{'s' * (s != 1)}" if s else ""]
    return " y ".join(p for p in partes if p)


def temporizador(j, m):
    import threading
    seg = duracion(m.string)
    if not seg:
        j.decir("¿De cuánto tiempo? Por ejemplo: temporizador de 10 minutos")
        return
    texto = _decir_tiempo(seg)

    def sonar():
        for _ in range(3):
            _bip()
        j.decir(f"Se acabó el temporizador de {texto}")

    threading.Timer(seg, sonar).start()
    j.decir(f"Temporizador de {texto}")


ARCHIVO_RECORDATORIOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recordatorios.json")


def _leer_recordatorios():
    import json
    try:
        with open(ARCHIVO_RECORDATORIOS, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def _guardar_recordatorios(lista):
    import json
    with open(ARCHIVO_RECORDATORIOS, "w", encoding="utf-8") as f:
        json.dump(lista, f, ensure_ascii=False, indent=1)


def cuando_y_que(texto, ahora=None):
    """'a las 5 estudiar' -> (datetime, 'estudiar'). None si no hay hora."""
    import datetime as dt
    ahora = ahora or dt.datetime.now()
    t = texto
    seg = duracion(t)
    if seg and re.search(r"\b(?:en|dentro de) ", t):
        cuando = ahora + dt.timedelta(seconds=seg)
        t = re.sub(r"\b(?:en|dentro de) (?:\S+ (?:y \S+ )?(?:horas?|minutos?|segundos?)(?: y media)?(?: y )?)+", " ", t)
        t = re.sub(r"\b(?:en|dentro de) media hora\b", " ", t)
    else:
        mh = re.search(r"\ba las? (\d{1,2}|[a-z]+)(?:(?: y)? (\d{1,2}|media|cuarto))?"
                       r"(?: (de la manana|de la tarde|de la noche|am|pm|a m|p m))?\b", t)
        if not mh:
            return None
        h = a_numero(mh.group(1), tope=24)
        if h is None:
            return None
        mi = {"media": 30, "cuarto": 15}.get(mh.group(2)) if mh.group(2) in ("media", "cuarto") \
            else int(mh.group(2)) if mh.group(2) else 0
        franja = mh.group(3) or ""
        t = t[:mh.start()] + " " + t[mh.end():]
        manana = re.search(r"\bpasado manana\b", t) and 2 or (re.search(r"\bmanana\b", t) and 1) or 0
        t = re.sub(r"\b(?:pasado )?manana\b", " ", t)
        base = (ahora + dt.timedelta(days=manana)).replace(second=0, microsecond=0)
        if franja in ("de la tarde", "de la noche", "pm", "p m") and h < 12:
            opciones = [h + 12]
        elif franja in ("de la manana", "am", "a m"):
            opciones = [h % 12]
        else:  # sin franja: la próxima vez que sean esas horas
            opciones = [h, h + 12] if h < 12 else [h]
        candidatos = [base.replace(hour=o % 24, minute=mi) for o in opciones]
        if not manana:
            candidatos = [c if c > ahora else c + dt.timedelta(days=1) for c in candidatos]
        cuando = min(candidatos)
    que = re.sub(r"^\s*(?:que|de|a|para)\s+", "", " ".join(t.split())).strip()
    return cuando, que or "lo que me pediste"


def recordatorio(j, m):
    r = cuando_y_que(m.group("resto") or "")
    if not r:
        j.decir("Dime cuándo. Por ejemplo: recuérdame a las 5 estudiar")
        return
    cuando, que = r
    lista = _leer_recordatorios()
    lista.append({"cuando": cuando.isoformat(timespec="minutes"), "que": que})
    _guardar_recordatorios(lista)
    import datetime as dt
    dia = "hoy" if cuando.date() == dt.date.today() else \
        "mañana" if cuando.date() == dt.date.today() + dt.timedelta(days=1) else cuando.strftime("el %d/%m")
    j.decir(f"Te recordaré {que} {dia} a las {cuando.strftime('%I:%M %p').lstrip('0')}")


def mis_recordatorios(j, m):
    import datetime as dt
    lista = sorted(_leer_recordatorios(), key=lambda r: r["cuando"])
    if not lista:
        j.decir("No tienes recordatorios")
        return
    j.decir(f"Tienes {len(lista)}. " + ". ".join(
        f"{r['que']} a las {dt.datetime.fromisoformat(r['cuando']).strftime('%I:%M %p').lstrip('0')}"
        for r in lista[:5]))


def revisar_recordatorios(j):
    """Lo llama un hilo cada 15 s. Avisa los que ya tocan (también los vencidos con Jarvis apagado)."""
    import datetime as dt
    lista = _leer_recordatorios()
    ahora = dt.datetime.now()
    tocan = [r for r in lista if dt.datetime.fromisoformat(r["cuando"]) <= ahora]
    if not tocan:
        return
    _guardar_recordatorios([r for r in lista if r not in tocan])
    for r in tocan:
        _bip()
        _bip()
        j.decir(f"Leonel, te recuerdo: {r['que']}")


# ---------- Buenos días y clima (Open-Meteo: gratis, sin clave) ----------
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]
CODIGOS_CLIMA = [(0, "despejado"), (2, "parcialmente nublado"), (3, "nublado"), (48, "con niebla"),
                 (57, "lloviznando"), (67, "lloviendo"), (77, "nevando"), (82, "con aguaceros"),
                 (99, "con tormenta")]


def _hora_dicha(t):
    return t.strftime("%I:%M %p").lstrip("0").replace("AM", "de la mañana").replace("PM", "de la tarde")


def ciudad_en(j, texto):
    """'clima en san sebastian' -> 'san sebastian' (clave de "ciudades" en config.json) o None."""
    t = _normal(texto or "")
    for clave in j.config.get("ciudades", {}):
        if _normal(clave) in t:
            return clave
    return None


def preguntar_ciudad(j):
    ciudades = j.config.get("ciudades", {})
    defecto = j.config.get("ciudad_por_defecto") or next(iter(ciudades), None)
    if len(ciudades) < 2 or not j.escuchar_orden:
        return defecto
    nombres = [c["nombre"] for c in ciudades.values()]
    j.decir(f"¿Estás en {' o en '.join(nombres)}?")
    return ciudad_en(j, j.reconocer_google(j.escuchar_orden())) or defecto


def texto_clima(j, clave):
    """Frase corta del clima de hoy, o None si no hay ciudad o internet."""
    c = j.config.get("ciudades", {}).get(clave)
    if not c:
        return None
    import json
    import urllib.request
    url = (f"https://api.open-meteo.com/v1/forecast?latitude={c['lat']}&longitude={c['lon']}"
           "&current=temperature_2m,weather_code&daily=temperature_2m_max,temperature_2m_min,"
           "precipitation_probability_max&timezone=auto&forecast_days=1")
    try:
        with urllib.request.urlopen(url, timeout=6) as r:
            d = json.load(r)
    except Exception as e:
        j.log(f"Clima falló ({type(e).__name__}: {e})")
        return None
    ahora, dia = d["current"], d["daily"]
    cielo = next(n for tope, n in CODIGOS_CLIMA if ahora["weather_code"] <= tope)
    frase = (f"En {c['nombre']} hay {round(ahora['temperature_2m'])} grados y está {cielo}. "
             f"Hoy, entre {round(dia['temperature_2m_min'][0])} y {round(dia['temperature_2m_max'][0])} grados")
    lluvia = dia.get("precipitation_probability_max", [None])[0]
    return frase + (f", con {lluvia} por ciento de probabilidad de lluvia" if lluvia else "")


def clima(j, m):
    clave = ciudad_en(j, m.string) or preguntar_ciudad(j)
    j.decir(texto_clima(j, clave) or "No pude ver el clima ahora")


def buenos_dias(j, m):
    import datetime as dt
    ahora = dt.datetime.now()
    saludo = "Buenos días" if ahora.hour < 12 else "Buenas tardes" if ahora.hour < 19 else "Buenas noches"
    j.decir(f"{saludo}, señor. Son las {_hora_dicha(ahora)} del {DIAS[ahora.weekday()]} "
            f"{ahora.day} de {MESES[ahora.month - 1]}")
    if j.config.get("ciudades"):
        frase = texto_clima(j, preguntar_ciudad(j))
        if frase:  # sin internet: se salta el clima
            j.decir(frase)
    hoy = sorted((r for r in _leer_recordatorios() if r["cuando"][:10] == ahora.date().isoformat()),
                 key=lambda r: r["cuando"])
    if hoy:
        j.decir("Hoy tienes: " + ". ".join(
            f"{r['que']} a las {_hora_dicha(dt.datetime.fromisoformat(r['cuando']))}" for r in hoy[:5]))
    else:
        j.decir("No tienes recordatorios para hoy")


# ---------- Apagar, suspender, hibernar (siempre preguntan) ----------
def _energia_pc(j, pregunta, aviso, accion):
    if not confirmar(j, pregunta):
        j.decir("Cancelado")
        return
    if j.simular:
        j.log(f"SIMULADO: {aviso}")
        return
    j.decir(aviso)
    accion()


def apagar_pc(j, m):
    _energia_pc(j, "¿Seguro que apago la PC? Di sí o no", "Apagando en 10 segundos",
                lambda: subprocess.run(["shutdown", "/s", "/t", "10"], creationflags=subprocess.CREATE_NO_WINDOW))


def suspender_pc(j, m):
    _energia_pc(j, "¿Seguro que suspendo la PC? Di sí o no", "Suspendiendo",
                lambda: ctypes.windll.powrprof.SetSuspendState(False, False, False))


def hibernar_pc(j, m):
    def hibernar():
        r = subprocess.run(["shutdown", "/h"], creationflags=subprocess.CREATE_NO_WINDOW)
        if r.returncode:
            j.decir("No pude hibernar. Puede que la hibernación esté apagada")
    _energia_pc(j, "¿Seguro que hiberno la PC? Di sí o no", "Hibernando", hibernar)


# ---------- Discord y OBS (atajos de config.json) ----------
def mutear_discord(j, m):
    teclas(j.config.get("atajos", {}).get("discord_mute", "ctrl+shift+f9"))
    j.log("Atajo de Discord: silenciar micrófono")


def obs_grabar(j, m):
    import psutil
    if not any((p.info["name"] or "").lower() == "obs64.exe" for p in psutil.process_iter(["name"])):
        exe = j.config.get("obs_exe", r"C:\Program Files\obs-studio\bin\64bit\obs64.exe")
        if not os.path.exists(exe):
            j.decir("No encuentro OBS")
            return
        # OBS cerrado: lo abre ya grabando (debe arrancar desde su carpeta)
        subprocess.Popen([exe, "--startrecording", "--minimize-to-tray"], cwd=os.path.dirname(exe))
        j.decir("Abriendo OBS y grabando")
        return
    teclas(j.config.get("atajos", {}).get("obs_grabar", "ctrl+shift+f11"))
    j.decir("Grabando")


def obs_parar(j, m):
    teclas(j.config.get("atajos", {}).get("obs_parar", "ctrl+shift+f12"))
    j.decir("Grabación detenida")


# ---------- Volumen (pycaw) ----------
def _volumen():
    from pycaw.pycaw import AudioUtilities
    dev = AudioUtilities.GetSpeakers()
    if hasattr(dev, "EndpointVolume"):  # pycaw nuevo
        return dev.EndpointVolume
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import IAudioEndpointVolume
    from ctypes import POINTER, cast
    itf = dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(itf, POINTER(IAudioEndpointVolume))


def _poner_volumen(j, nivel, hablar=True):
    v = _volumen()
    nivel = max(0, min(100, nivel))
    v.SetMute(0, None)
    v.SetMasterVolumeLevelScalar(nivel / 100, None)
    if hablar:
        j.decir(f"Volumen al {nivel} por ciento")
    return nivel


def _nivel_actual():
    return round(_volumen().GetMasterVolumeLevelScalar() * 100)


PASO_VOLUMEN = 10  # % por defecto al subir/bajar


def veces_y_paso(texto):
    """'sube el volumen 3 veces' -> (3, 10); 'sube el volumen 25%' -> (1, 25);
    'baja el volumen dos veces 5 por ciento' -> (2, 5); 'sube el volumen' -> (1, 10)."""
    veces = 1
    mv = re.search(r"(\S+) (?:veces|vez)\b", texto)
    if mv:
        veces = a_numero(mv.group(1)) or 1
        texto = texto[:mv.start()] + texto[mv.end():]
    resto = re.sub(r"\bun[oa]?\b|\bpoco\b", " ", texto)  # "un 20%", "un poco"
    paso = a_numero(resto) or PASO_VOLUMEN
    return max(1, min(veces, 10)), max(1, min(paso, 100))


def _cambiar_volumen(j, m, signo):
    veces, paso = veces_y_paso(m.string)
    nivel = _nivel_actual()
    for _ in range(veces):  # la misma acción N veces
        nivel = _poner_volumen(j, nivel + signo * paso, hablar=False)
    j.decir(f"Volumen al {nivel} por ciento")


def subir_volumen(j, m):
    _cambiar_volumen(j, m, +1)


def bajar_volumen(j, m):
    _cambiar_volumen(j, m, -1)


def volumen_a(j, m):
    n = a_numero(m.group("n") or m.group("n2"))
    if n is None:
        j.decir("No entendí el número")
    else:
        _poner_volumen(j, n)


def silencio(j, m):
    _volumen().SetMute(1, None)
    j.log("Silencio activado")


def quitar_silencio(j, m):
    _volumen().SetMute(0, None)
    j.decir("Sonido activado")


# ---------- Música ----------
def abrir_youtube_music(j, m):
    """Abre la app de YouTube Music de la barra de tareas; si no existe, el navegador."""
    j.decir("Abriendo YouTube Music")
    ruta = buscar_programa(j, "youtube music")
    if ruta:
        lanzar(ruta)
    else:
        webbrowser.open("https://music.youtube.com")


def abrir_en_youtube_music(j, url):
    """Abre la canción DENTRO de la app (PWA de Brave/Chrome/Edge) si existe."""
    ruta = buscar_programa(j, "youtube music")
    if ruta and ruta.lower().endswith(".lnk"):
        try:
            import win32com.client
            lnk = win32com.client.Dispatch("WScript.Shell").CreateShortcut(ruta)
            args = lnk.Arguments
            app = re.search(r"--app-id=(\S+)", args)
            perfil = re.search(r"--profile-directory=(\S+)", args)
            if app:
                cmd = [lnk.TargetPath, f"--app-id={app.group(1)}",
                       f"--app-launch-url-for-shortcuts-menu-item={url}"]
                if perfil:
                    cmd.insert(1, f"--profile-directory={perfil.group(1)}")
                subprocess.Popen(cmd)
                return
        except Exception as e:
            j.log(f"No pude abrir la app de YouTube Music ({e}); uso el navegador")
    webbrowser.open(url)


PEDIR = r"\b(?:pon|ponme|ponle|pone|reproduce|reproducir|toca|tocame|escuchar)\b"
GENERICO = {"", "algo", "musica", "música", "una cancion", "una canción", "cancion", "canción",
            "algo de musica", "algo de música", "de", "la"}


def sacar_cancion(texto):
    """'Jarvis abre YouTube Music y pon Sunflower de Rex Orange County' -> 'sunflower de rex orange county'."""
    if not texto:
        return None
    t = re.sub(r"[^\w' ]+", " ", texto.lower())
    m = re.search(PEDIR + r"\s*(.*)$", t)
    q = m.group(1) if m else t
    q = re.sub(r"^(?:la |una |el )?(?:canci[oó]n|m[uú]sica|tema)\b(?: de)?\s*", "", q.strip())
    q = re.sub(r"\s+en (?:youtube|you tube)(?: music)?$", "", q).strip()
    return None if q in GENERICO else q


def musica(j, m):
    """Toda orden con música/YouTube/pon/reproduce llega aquí (nunca a abrir_programa).
    El texto ya viene de Google (entiende inglés). Si vino de Vosk (sin internet),
    los nombres de canciones no son confiables: no busca nada raro."""
    quiere = re.search(PEDIR + r"|\bcancion\b|^(?:pon|reproduc|toca)", m.string)
    consulta = sacar_cancion(m.string) if re.search(PEDIR, m.string) else None

    if not quiere and not consulta:
        return abrir_youtube_music(j, m)
    if j.google_fallo:
        j.decir("No te entendí la canción")
        return
    if not consulta and j.escuchar_orden:
        j.decir("¿Qué canción?")
        consulta = sacar_cancion(j.reconocer_google(j.escuchar_orden()))
    if not consulta:
        j.decir("No te entendí la canción")
        return
    poner_cancion(j, consulta)


def poner_cancion(j, consulta):
    j.log(f"Buscando en YouTube Music: {consulta!r}")
    try:
        from ytmusicapi import YTMusic
        res = YTMusic().search(consulta, filter="songs", limit=1)
    except Exception as e:
        j.log(f"Error ytmusicapi: {e}")
        res = []
    if not res or not res[0].get("videoId"):
        j.decir("No encontré esa canción")
        return
    r = res[0]
    artistas = ", ".join(a["name"] for a in r.get("artists") or [])
    j.decir(f"Poniendo {r.get('title')} de {artistas}")
    abrir_en_youtube_music(j, f"https://music.youtube.com/watch?v={r['videoId']}")


# ---------- Programas ----------
# Jarvis conoce solo los accesos directos de la barra de tareas, menú Inicio y Escritorio.
CARPETAS_ACCESOS = [
    os.path.expandvars(r"%APPDATA%\Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar"),
    os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs"),
    os.path.expandvars(r"%PROGRAMDATA%\Microsoft\Windows\Start Menu\Programs"),
    os.path.join(os.path.expanduser("~"), "Desktop"),
    os.path.join(os.path.expanduser("~"), "OneDrive", "Escritorio"),
    os.path.expandvars(r"%PUBLIC%\Desktop"),
]
NO_PROGRAMA = re.compile(r"uninstall|desinstal|readme|license|licencia|history|ayuda|help|manual|"
                         r"release notes|novedades|documentation|manuals")
_accesos = None


def _normal(texto):
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^\w ]+", " ", t).split())


def accesos():
    """{'discord': 'C:\\...\\Discord.lnk', ...}. La barra de tareas gana si hay repetidos."""
    global _accesos
    if _accesos is None:
        _accesos = {}
        for carpeta in CARPETAS_ACCESOS:
            for raiz, _, archivos in os.walk(carpeta):
                for a in archivos:
                    if a.lower().endswith((".lnk", ".url")):
                        nombre = _normal(a.rsplit(".", 1)[0])
                        if nombre and not NO_PROGRAMA.search(nombre):
                            _accesos.setdefault(nombre, os.path.join(raiz, a))
    return _accesos


def buscar_programa(j, nombre):
    """Nombre dicho -> ruta. Orden: alias de config.json, nombre exacto, parte del nombre, parecido."""
    nombre = _normal(re.sub(r"\b(?:por favor|porfa|porfavor)\b", "", nombre))
    alias = {_normal(k): v for k, v in j.config.get("programas", {}).items()}
    acc = accesos()
    if nombre in alias:
        valor = alias[nombre]
        return acc.get(_normal(valor), valor)  # el alias puede ser el nombre de un acceso
    if nombre in acc:
        return acc[nombre]
    parecidos = [k for k in acc if len(nombre) >= 3 and (k.startswith(nombre) or f" {nombre}" in f" {k}")]
    if parecidos:
        return acc[min(parecidos, key=len)]
    cerca = difflib.get_close_matches(nombre, list(acc) + list(alias), n=1, cutoff=0.75)
    if cerca:
        return buscar_programa(j, cerca[0])  # cerca[0] es un alias o acceso exacto
    return None


def lanzar(ruta):
    """Abre un programa. Si Jarvis corre como admin, lo abre como usuario normal (vía explorer)."""
    if os.path.isabs(ruta) and ctypes.windll.shell32.IsUserAnAdmin():
        subprocess.Popen(["explorer.exe", ruta])
    else:
        os.startfile(ruta)


def abrir_programa(j, m):
    nombre = m.group("prog").strip()
    if abrir_lugar(j, nombre):
        return
    ruta = buscar_programa(j, nombre)
    if not ruta:
        j.decir(f"No encontré {nombre}")
        return
    visible = os.path.splitext(os.path.basename(ruta))[0] if os.path.isabs(ruta) else nombre
    j.decir(f"Abriendo {visible}")
    j.log(f"Abriendo {ruta}")
    lanzar(ruta)


# ---------- Modo juego ----------
NO_JUEGO = re.compile(r"steamworks|redistributable|proton|sdk|runtime|soundtrack")


def juegos(j):
    """{'the outlast trials': 'steam://rungameid/1304930', 'valorant': 'VALORANT', ...}
    Steam y Epic se leen solos; los demás vienen de "juegos" en config.json."""
    lista = {}
    steam = r"C:\Program Files (x86)\Steam\steamapps"
    try:
        with open(os.path.join(steam, "libraryfolders.vdf"), encoding="utf-8") as f:
            bibliotecas = [p.replace("\\\\", "\\") for p in re.findall(r'"path"\s+"([^"]+)"', f.read())]
    except OSError:
        bibliotecas = []
    for b in bibliotecas:
        carpeta = os.path.join(b, "steamapps")
        for a in (os.listdir(carpeta) if os.path.isdir(carpeta) else []):
            if a.startswith("appmanifest_"):
                with open(os.path.join(carpeta, a), encoding="utf-8", errors="ignore") as f:
                    t = f.read()
                appid, nombre = re.search(r'"appid"\s+"(\d+)"', t), re.search(r'"name"\s+"([^"]+)"', t)
                if appid and nombre and not NO_JUEGO.search(nombre.group(1).lower()):
                    lista[_normal(nombre.group(1))] = f"steam://rungameid/{appid.group(1)}"
    epic = r"C:\ProgramData\Epic\EpicGamesLauncher\Data\Manifests"
    for a in (os.listdir(epic) if os.path.isdir(epic) else []):
        if a.endswith(".item"):
            try:
                import json
                with open(os.path.join(epic, a), encoding="utf-8") as f:
                    d = json.load(f)
                lista[_normal(d["DisplayName"])] = \
                    f"com.epicgames.launcher://apps/{d['AppName']}?action=launch&silent=true"
            except Exception:
                pass
    for k, v in j.config.get("juegos", {}).items():
        lista[_normal(k)] = v
    return lista


def elegir_juego(j, texto):
    """'outlast' -> ('the outlast trials', 'steam://...'). None si no lo reconoce."""
    lista = juegos(j)
    t = _normal(re.sub(r"\b(?:el|la|juego|quiero|abre|abrir|jugar|al|a|de|por favor)\b", " ", texto or ""))
    if not t:
        return None
    if t in lista:
        return t, lista[t]
    for k in sorted(lista, key=len):
        if t in k or k in t:
            return k, lista[k]
    cerca = difflib.get_close_matches(t, list(lista), n=1, cutoff=0.6)
    return (cerca[0], lista[cerca[0]]) if cerca else None


def modo_juego(j, m):
    cfg = j.config.get("modo_juego", {})
    lista = juegos(j)
    nombre = (m.group("juego") or "").strip()
    if not nombre and j.escuchar_orden:
        j.decir("¿Qué juego quieres abrir?")
        nombre = j.reconocer_google(j.escuchar_orden()) or ""
    elegido = elegir_juego(j, nombre)
    if not elegido:
        j.decir("¿Qué juego? Tengo " + ", ".join(sorted(lista)))
        return
    juego, valor = elegido
    j.decir(f"Modo juego activado. Abriendo {juego}")
    for exe in cfg.get("cerrar", []):  # cierre normal (sin /F): el programa puede guardar
        subprocess.run(["taskkill", "/IM", exe], capture_output=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
        j.log(f"Modo juego: cerrar {exe}")
    if cfg.get("limpiar_ram"):
        limpiar_ram(j, m)
    j.log(f"Abriendo juego {juego}: {valor}")
    if "://" in valor:
        os.startfile(valor)
    else:
        lanzar(buscar_programa(j, valor) or valor)


# ---------- Buscar archivos ----------
def buscar_archivo(j, m):
    """Abre el Explorador de Windows con la búsqueda hecha (search-ms)."""
    from urllib.parse import quote
    q = m.group("q").strip()
    donde = _normal(re.sub(r"^(?:el|la|los|las|mis?)\s+", "", m.group("donde") or ""))
    lugares = {_normal(k): v for k, v in j.config.get("lugares_busqueda", {}).items()}
    for k in sorted(lugares, key=len, reverse=True):  # "busca en descargas el informe"
        mq = re.match(rf"en (?:el |la |mis? )?{re.escape(k)} (?:(?:el|la|los|las|un|una) )?(.+)", q) if k else None
        if mq:
            donde, q = k, mq.group(1)
            break
    carpeta = lugares.get(donde)
    if carpeta is None:
        cerca = difflib.get_close_matches(donde, [k for k in lugares if k], n=1, cutoff=0.7)
        if cerca:
            carpeta = lugares[cerca[0]]
        else:  # "en X" era parte del nombre: busca todo junto
            q, carpeta, donde = f"{q} en {m.group('donde')}", lugares.get("", os.path.expanduser("~")), ""
    nombre_lugar = donde or "tu carpeta de usuario"
    j.decir(f"Buscando {q} en {nombre_lugar}")
    url = f"search-ms:query={quote(q)}&crumb=location:{quote(carpeta)}"
    j.log(f"Explorador: {url}")
    os.startfile(url)  # explorer.exe <url> no abre nada; ShellExecute sí


def abrir_lugar(j, nombre):
    """'explorador de archivos en imagenes', 'carpeta de descargas', 'mis documentos' -> abre esa carpeta.
    Devuelve True si era una carpeta."""
    lugares = {_normal(k): v for k, v in j.config.get("lugares_busqueda", {}).items() if k}
    original = _normal(nombre)
    s = re.sub(r"^(?:(?:el|la|los|las|mis?) )?(?:explorador(?: de archivos)?|archivos|carpetas?)"
               r"(?: (?:de|del|en))?(?: |$)", "", original)
    dijo_carpeta = s != original
    s = re.sub(r"^(?:el|la|los|las|mis?) ", "", s).strip()
    if not s:
        return False  # "abre el explorador" a secas: lo abre el alias de programas
    cerca = s if s in lugares else None
    if not cerca and dijo_carpeta:  # parecido solo si dijo "carpeta"/"archivos" ("discord" != "disco")
        cerca = next(iter(difflib.get_close_matches(s, list(lugares), n=1, cutoff=0.8)), None)
    if not cerca:
        return False
    j.decir(f"Abriendo {cerca}")
    j.log(f"Abriendo carpeta {lugares[cerca]}")
    lanzar(lugares[cerca])
    return True


# ---------- RAMMap ----------
def comandos_rammap(j):
    exe = os.path.normpath(os.path.join(j.carpeta, j.config["rammap"]["exe"]))
    return [[exe, "-AcceptEula", paso] for paso in j.config["rammap"]["pasos"]]


def limpiar_ram(j, m):
    cmds = comandos_rammap(j)
    if not os.path.exists(cmds[0][0]):
        j.decir("No encuentro RAMMap en la carpeta tools")
        return
    if j.simular:
        for c in cmds:
            j.log("SIMULADO: " + subprocess.list2cmdline(c))
        j.decir("Simulación de limpieza de RAM lista")
        return
    j.decir("Limpiando la RAM")
    if ctypes.windll.shell32.IsUserAnAdmin():
        for c in cmds:
            j.log("Ejecutando: " + subprocess.list2cmdline(c))
            subprocess.run(c, creationflags=subprocess.CREATE_NO_WINDOW, timeout=120)
    else:
        # Sin admin: Windows muestra su aviso de UAC normal, una vez por paso.
        j.log("Sin admin: pidiendo permiso a Windows (UAC)")
        for c in cmds:
            ctypes.windll.shell32.ShellExecuteW(None, "runas", c[0],
                                                subprocess.list2cmdline(c[1:]), None, 0)
    j.decir("Limpieza de RAM terminada")


# ---------- Modo de energía (ventiladores) ----------
# shortcut: usa el modo de energía de Windows (Configuración > Energía). No mueve los ventiladores
# directo: cambia cuánta potencia usa la PC y así cuánto calor hace. El control directo de HP
# (OMEN Gaming Hub, WMI hpqBIntM) escribe en el BIOS: solo si el usuario lo aprueba.
MODOS_ENERGIA = {
    "silencioso": ("961cc777-2547-4f9d-8174-7d86181b8a7a", "máxima eficiencia, más silencioso"),
    "equilibrado": ("00000000-0000-0000-0000-000000000000", "equilibrado"),
    "rendimiento": ("ded574b5-45a0-4f42-8737-46345c09c238", "máximo rendimiento"),
}
ALIAS_MODO = {"silencio": "silencioso", "ahorro": "silencioso", "ahorro de energia": "silencioso",
              "eficiencia": "silencioso", "minimo": "silencioso", "normal": "equilibrado", "balanceado": "equilibrado",
              "turbo": "rendimiento", "maximo": "rendimiento", "tope": "rendimiento"}


def _guid(texto):
    import uuid
    return (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(texto).bytes_le)


def modo_energia_actual():
    g = (ctypes.c_byte * 16)()
    ctypes.windll.powrprof.PowerGetEffectiveOverlayScheme(ctypes.byref(g))
    import uuid
    actual = str(uuid.UUID(bytes_le=bytes(bytearray(g))))
    return next((n for n, (gu, _) in MODOS_ENERGIA.items() if gu == actual), actual)


def poner_modo_energia(nombre):
    """Devuelve 0 si Windows aceptó el modo."""
    return ctypes.windll.powrprof.PowerSetActiveOverlayScheme(ctypes.byref(_guid(MODOS_ENERGIA[nombre][0])))


def modo_energia(j, m):
    pedido = (m.group("modo") or m.group("vent") or m.group("vent2") or "").strip()
    nombre = ALIAS_MODO.get(pedido, pedido)
    if nombre not in MODOS_ENERGIA:
        j.decir("No conozco ese modo")
        return
    if j.simular:
        j.log(f"SIMULADO: modo de energía {nombre}")
    elif poner_modo_energia(nombre) != 0:
        j.decir("Windows no me dejó cambiar el modo")
        return
    j.decir(f"Modo {MODOS_ENERGIA[nombre][1]}")


def borrar_memoria(j, m):
    import cerebro
    cerebro.borrar_memoria(j)
    j.decir("Listo, borré mi memoria")


# ---------- Voz: Alex (Kokoro, local), Álvaro (mayordomo, edge) o normal (Jorge, edge) ----------
ALVARO = ("es-ES-AlvaroNeural", "-8%", "-5Hz")
# nombre: (motor, voz edge, rate, pitch, lo que dice). Con Alex, edge queda en Álvaro como respaldo.
VOCES = {"alex": ("kokoro", *ALVARO, "Voz de Alex activada, señor"),
         "alvaro": ("edge", *ALVARO, "Voz de Álvaro activada, señor"),
         "normal": ("edge", "es-MX-JorgeNeural", "+0%", "+0Hz", "Listo, uso la voz normal")}
ORDEN_VOCES = ["alex", "alvaro", "normal"]  # "cambia de voz" rota en este orden


def voz_actual(j):
    if j.motor_voz == "kokoro":
        return "alex"
    return "alvaro" if j.voz_edge == ALVARO[0] else "normal"


def cambiar_voz(j, m):
    """'cambia de voz' rota Alex -> Álvaro -> normal; 'pon la voz de alex / alvaro / normal' elige.
    Se guarda en config.json."""
    pide = m.groupdict().get("cual") or ""
    cual = next((v for v in ORDEN_VOCES if v in pide), None)
    if not cual:
        cual = "alvaro" if re.search(r"jarvis|mayordomo", pide) else \
            ORDEN_VOCES[(ORDEN_VOCES.index(voz_actual(j)) + 1) % len(ORDEN_VOCES)]
    j.motor_voz, j.voz_edge, j.voz_rate, j.voz_pitch, aviso = VOCES[cual]
    if j.motor_voz != "kokoro" and j._kokoro is not None:
        j._kokoro.kill()  # libera la RAM del ayudante Kokoro
        j._kokoro = None
    j.kokoro_falla_hasta = 0.0
    ruta = os.path.join(j.carpeta, "config.json")
    with open(ruta, encoding="utf-8-sig") as f:
        texto = f.read()
    # cambia solo esas líneas para no desordenar el resto del archivo
    cambios = (("motor_voz", j.motor_voz), ("voz", j.voz_edge), ("voz_rate", j.voz_rate), ("voz_pitch", j.voz_pitch))
    for campo, valor in cambios:
        texto, n = re.subn(rf'"{campo}": "[^"]*"', f'"{campo}": "{valor}"', texto, count=1)
        if not n:
            texto = texto.replace("{", f'{{\n  "{campo}": "{valor}",', 1)
    if not j.simular:
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(texto)
    j.config.update(cambios)
    j.decir(aviso)


# ---------- Salir ----------
def apagar(j, m):
    j.decir("Hasta luego, Leonel")
    return False


VOL = r"(?:el )?(?:volumen|sonido)"
# números en palabras para "por ciento de mil doscientos" (sin "un/una/uno": "de una vez" no es cuenta)
NUM_PALABRA = r"(?:" + "|".join(sorted(set(NUMEROS) - {"un", "una", "uno"} | {"mil"}, key=len, reverse=True)) + r")\b"
ORDENES = [
    # recordatorio y buscar van PRIMERO: "recuérdame limpiar la RAM" o "busca rammap" no ejecutan nada
    (r"^(?:recuerdame|recordarme|recuerdame que|pon un recordatorio|avisame)\b(?: que)?(?P<resto>.*?(?:a las?|en|dentro de) .*)$",
     recordatorio),
    (r"\b(?:mis recordatorios|que recordatorios|lista de recordatorios)\b", mis_recordatorios),
    (r"\b(?:borra|olvida|limpia)(?: toda)? tu memoria\b|^olvida todo\b", borrar_memoria),
    (r"\b(?:cambia|cambiar|cambiale) (?:de |la |tu )?voz\b|\b(?:usa|pon|ponte|cambia a) (?:la |tu )?(?P<cual>voz (?:de )?(?:normal|jarvis|mayordomo|alex|alvaro))\b",
     cambiar_voz),
    (r"^(?:buenos dias|buen dia|buenas tardes|buenas noches)\b", buenos_dias),
    (r"\b(?:clima|temperatura|que tiempo hace|va a llover|llovera|esta lloviendo)\b", clima),
    (r"\bapaga(?:r)? (?:la |el )?(?:pc|computadora|compu|maquina|laptop|equipo)\b", apagar_pc),
    (r"\bsuspend(?:e|er|ela)\b|\b(?:pon|manda)(?: a)? (?:la |el )?(?:pc|computadora|compu|laptop) a dormir\b",
     suspender_pc),
    (r"\bhiberna(?:r|la)?\b", hibernar_pc),
    (r"^(?:busca|buscame|buscar|encuentra|encuentrame)\b(?: (?:el|la|los|las|mis?|un|una))?"
     r"(?: (?:archivos?|carpetas?|documentos?|fotos?|videos?|canciones|cancion))?"
     r"(?: (?:de|del|llamad[oa]s?|que se llama))? (?P<q>.+?)(?: en (?P<donde>[^ ].*))?$", buscar_archivo),
    (r"\b(?:temporizador|cronometro|timer|alarma)\b", temporizador),
    # cuentas ANTES que volumen/brillo: "el 37% de 1200" o "1200 más el 15%" son cuentas, no volumen
    (r"^(?:cuanto|cuantos|calcula)\b|\d+ (?:por(?! ?ciento)|x|entre|dividido|mas|menos|multiplicado) (?:\d|[a-z])|"
     rf"(?:%| por ?ciento) (?:de|del) (?:\d|{NUM_PALABRA})|(?:\d|\b{NUM_PALABRA}) (?:mas|menos) (?:el |un )?\S+(?:%| por ?ciento)",
     calcular),
    (r"\bmodo (?:juego|gamer|gaming|jugar)\b(?: (?:con|de|y|y abre|abre|para))*(?: (?P<juego>.+))?$", modo_juego),
    (r"(?:limpia|libera|vacia|ejecuta|haz)\b.*\bram\b|\bram ?map\b", limpiar_ram),
    (r"apagate|adios|apaga(?:te)? (?:jarvis|leo)|cierrate|cierra (?:jarvis|leo)|terminar|duermete", apagar),
    (r"\breinicia(?:r)? (?:la |el )?(?:pc|computadora|compu|maquina|laptop|equipo)\b", reiniciar_pc),
    (r"\bbloquea(?:r)? (?:la |el )?(?:pc|computadora|compu|pantalla|sesion|equipo)\b", bloquear),
    (r"\bminimiza(?:r)?(?: todo| todas las ventanas| las ventanas)\b|\b(?:muestra(?:me)?(?: el)?|ve al|ir al) escritorio\b",
     minimizar_todo),
    (r"\b(?:captura|screenshot|pantallazo)\b", captura),
    (r"\b(?:para|parar|deten|detener|termina|corta|deja)(?: de| la)? grab", obs_parar),
    (r"\b(?:empieza|inicia|comienza|empezar|iniciar|activa|ponte)(?: a)? grab|^graba\b|\binicia(?:r)? (?:la )?grabacion\b",
     obs_grabar),
    (r"\bdiscord\b.*\b(?:mute|mutea|silencio|silencia|micro)|\b(?:mutea|silencia|desmutea|muteame|desmuteame)\b.*\bdiscord\b",
     mutear_discord),
    (r"^(?:cierra|cerrar|finaliza|mata|termina)(?: (?:la )?tarea(?: de)?)?(?: (?:el|la|los|las))? (?P<prog>.+)$",
     cerrar_programa),
    # controles de música: antes de "música" ("pon pausa", "otra canción")
    (r"^(?:pausa|pausala|pon pausa|deten la musica|para la musica|para la cancion|detén)\b|"
     r"^(?:sigue|continua|reanuda|play|dale play|quita la pausa|reproduce de nuevo)$", pausa),
    (r"^(?:siguiente|la siguiente|otra cancion|cambia(?:la)?(?: de)? cancion|salta(?:la)?|pasa(?:la)?|adelanta)\b",
     siguiente),
    (r"^(?:anterior|la anterior|regresa(?:la)?|cancion anterior|atras)\b", anterior),
    (r"\bque (?:suena|esta sonando|cancion es|cancion esta)\b|\bcomo se llama (?:esta|la) cancion\b", que_suena),
    (r"\bsalida\b(?: (?:de )?audio| de sonido)?(?: (?:a|en|por|al|a los|a las|los|las))?(?: (?P<disp>.+))?$|"
     r"^cambia (?:el |la )?(?:audio|sonido)(?: (?:a|al|a los|a las|por))?(?: (?P<disp2>.+))?$", salida_audio),
    (r"\bmodo (?:de )?(?P<modo>silencioso|silencio|equilibrado|normal|balanceado|rendimiento|turbo|maximo|"
     r"ahorro de energia|ahorro|eficiencia)\b|\bventiladores? (?:al|a|en el|en) (?P<vent>maximo|tope|minimo|silencio)\b|"
     r"\bventiladores? (?:en )?(?P<vent2>silencioso|normal|turbo)\b", modo_energia),
    (r"\bbrillo (?:al|a) (?P<n>.+)|^(?!.*\b(?:sube|subele|baja|bajale|aumenta|reduce)\b).*\bbrillo en (?P<n2>.+)",
     brillo_a),
    (r"\b(?:baja|bajale|reduce|menos)\b.*\bbrillo\b", bajar_brillo),
    (r"\b(?:sube|subele|aumenta|mas)\b.*\bbrillo\b", subir_brillo),
    # "al 45%" / "a 45" = poner exacto (va primero). "sube el volumen en 20" = subir 20.
    (rf"{VOL} (?:al|a) (?P<n>.+)|^(?!.*\b(?:sube|subele|baja|bajale|aumenta|reduce)\b).*{VOL} en (?P<n2>.+)",
     volumen_a),
    (rf"\b(?:baja|bajale|reduce|menos)\b.*{VOL}|bajale", bajar_volumen),
    (rf"\b(?:sube|subele|aumenta|mas)\b.*{VOL}|subele", subir_volumen),
    (r"quita(?:r)? (?:el )?silencio|activa (?:el )?sonido|desmutea", quitar_silencio),
    (r"^(?:silencio|mutea|calla(?:te)?)\b|silencia", silencio),
    # música va ANTES de "abre X": así "abre youtube..." nunca busca un programa
    # ...salvo "abre la carpeta de música": eso es una carpeta
    (r"^(?!.*\b(?:carpetas?|explorador|archivos)\b)(?:.*\byoutube\b|.*\bmusica\b|.*\bcancion\b|(?:pon|reproduc|toca))",
     musica),
    (r"^(?:abre|abrir|inicia|lanza) (?:el |la |los )?(?P<prog>.+)$", abrir_programa),
]
