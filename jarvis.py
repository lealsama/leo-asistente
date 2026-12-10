"""Jarvis-Leonel: asistente de voz con órdenes fijas (Vosk offline + pyttsx3).

Uso:
  python jarvis.py                                  escucha el micrófono
  python jarvis.py --texto "jarvis baja el volumen" prueba una frase escrita
  python jarvis.py --texto "..." --simular          no ejecuta RAMMap, solo muestra el comando
  python jarvis.py --probar-modelo                  solo verifica que el modelo Vosk carga
"""
import argparse
import difflib
import json
import logging
import os
import queue
import re
import sys
import time
import unicodedata

import comandos

CARPETA = os.path.dirname(os.path.abspath(__file__))
os.chdir(CARPETA)
for _s in (sys.stdout, sys.stderr):  # acentos bien en la consola
    if _s is not None and hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
logging.basicConfig(
    filename=os.path.join(CARPETA, "jarvis.log"), level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s", encoding="utf-8")


TASA, ANCHO = 16000, 2          # 16 kHz, 16 bit, mono
BLOQUE = 960                     # 60 ms por bloque del micrófono
SEG_BLOQUE = BLOQUE / TASA


def subir_ganancia(audio, pico_meta=24000, max_veces=8.0):
    """Sube la voz baja hasta un pico de ~73% (máx. x8) antes de mandarla a Google."""
    import audioop
    pico = audioop.max(audio, ANCHO)
    if pico <= 0:
        return audio
    factor = min(pico_meta / pico, max_veces)
    return audioop.mul(audio, ANCHO, factor) if factor > 1.05 else audio


def bip():
    try:
        import winsound
        winsound.Beep(1000, 110)
    except Exception:
        pass


RELLENO = {"oye", "hola", "hey", "ey", "eh", "y", "e", "a", "o"}
# lo único que puede ir antes del nombre (lo demás que no es RELLENO queda en la orden)
ANTES_DEL_NOMBRE = {"oye", "hola", "hey", "ey", "eh", "adios", "gracias", "buenos", "buen", "buenas", "dia", "dias", "tardes", "noches"}


def sonido(palabra):
    """Simplifica cómo suena: j/y/g/ll -> h, v -> b, letras repetidas una vez."""
    p = palabra.replace("ll", "h")
    p = p.translate(str.maketrans("jygvz", "hhhbs"))
    return "".join(c for i, c in enumerate(p) if i == 0 or c != p[i - 1])


def normalizar(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return re.sub(r"[^\w% ]+", " ", texto).split()


class Jarvis:
    def __init__(self, simular=False, voz=True):
        self.carpeta = CARPETA
        self.simular = simular
        with open(os.path.join(CARPETA, "config.json"), encoding="utf-8-sig") as f:
            self.config = json.load(f)
        self.nombre = self.config.get("nombre", "Leo")  # cómo se llama y a qué responde
        self.activacion = set(self.config["palabras_activacion"]) | set(normalizar(self.nombre))
        self.voz = voz
        self.voz_edge = self.config.get("voz", "es-MX-JorgeNeural")
        self.voz_rate = self.config.get("voz_rate", "+0%")
        self.voz_pitch = self.config.get("voz_pitch", "+0Hz")
        self.motor_voz = self.config.get("motor_voz", "edge")  # "kokoro" (local) o "edge" (internet)
        self.voz_kokoro = self.config.get("voz_kokoro", "em_alex")
        self.velocidad_kokoro = self.config.get("velocidad_kokoro", 1.0)
        self._kokoro = None  # proceso ayudante kokoro_voz.py (carga el modelo una vez)
        self.kokoro_falla_hasta = 0.0  # tras un fallo, usa edge-tts por 5 minutos
        self.edge_falla_hasta = 0.0  # tras un fallo, usa pyttsx3 por 5 minutos
        import threading
        self._voz_lock = threading.RLock()  # temporizadores hablan desde otro hilo
        self.texto = ""  # frase original (con símbolos) para la calculadora
        self.tts = None  # pyttsx3, se carga solo si edge-tts falla
        self.google_fallo = False  # True si Google no respondió (sin internet)
        self.escuchar_orden = None  # función () -> audio crudo; solo con micrófono
        self.cerebro = None  # IA en la nube (cerebro.py), se carga la primera vez que hace falta
        # "y utopias", "yutub"... -> "youtube" (más largas primero)
        variantes = sorted(self.config.get("variantes_youtube", []), key=len, reverse=True)
        self.re_youtube = re.compile(r"\b(?:" + "|".join(map(re.escape, variantes)) + r")\b") \
            if variantes else None
        if voz and self.motor_voz == "kokoro":
            self._kokoro_arrancar()  # carga en paralelo mientras Leo calibra el micrófono

    # ---------- Voz Kokoro (local, sin internet) ----------
    def _kokoro_arrancar(self):
        """Lanza kokoro_voz.py con .venv_kokoro (Python 3.14: onnxruntime no existe para 3.15)."""
        import queue as q
        import subprocess
        import threading
        py = os.path.join(CARPETA, ".venv_kokoro", "Scripts", "python.exe")
        self._kokoro = subprocess.Popen(
            [py, os.path.join(CARPETA, "kokoro_voz.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", creationflags=subprocess.CREATE_NO_WINDOW)
        self._kokoro_salida = q.Queue()

        def leer(proceso=self._kokoro, cola=self._kokoro_salida):  # respuestas del ayudante, línea por línea
            for linea in proceso.stdout:
                cola.put(linea.strip())
            cola.put("error: el ayudante se cerró")
        threading.Thread(target=leer, daemon=True).start()
        self._kokoro_listo = False

    def _kokoro_respuesta(self, espera):
        import queue as q
        try:
            return self._kokoro_salida.get(timeout=espera)
        except q.Empty:
            return "error: tardó demasiado"

    def _kokoro_esperar_listo(self, espera=60):
        if not self._kokoro_listo:
            r = self._kokoro_respuesta(espera)
            if r != "listo":
                raise RuntimeError(r)
            self._kokoro_listo = True
            self.log(f"Voz Kokoro lista ({self.voz_kokoro})")
        return True

    def _kokoro_wav(self, texto, ruta):
        if self._kokoro is None or self._kokoro.poll() is not None:
            self._kokoro_arrancar()
        self._kokoro_esperar_listo()
        self._kokoro.stdin.write(json.dumps({"texto": texto, "voz": self.voz_kokoro,
                                             "velocidad": self.velocidad_kokoro, "ruta": ruta}) + "\n")
        self._kokoro.stdin.flush()
        r = self._kokoro_respuesta(30)
        if r != "ok":
            self._kokoro.kill()  # se relanza en el próximo intento
            raise RuntimeError(r)

    def _decir_kokoro(self, texto):
        import tempfile
        fd, ruta = tempfile.mkstemp(suffix=".wav", prefix="leo_")
        os.close(fd)
        try:
            self._kokoro_wav(texto, ruta)
            self._tocar(ruta, "waveaudio")
        finally:
            try:
                os.remove(ruta)
            except OSError:
                pass

    def _tocar(self, ruta, tipo):
        """Reproduce un archivo con MCI (winmm) y espera a que termine."""
        import ctypes
        mci = ctypes.windll.winmm.mciSendStringW
        alias = f"jv{os.getpid()}"
        if mci(f'open "{ruta}" type {tipo} alias {alias}', None, 0, None):
            raise RuntimeError("MCI no pudo abrir el audio")
        mci(f"play {alias} wait", None, 0, None)
        mci(f"close {alias}", None, 0, None)

    def reconocer_google(self, audio):
        """Audio crudo -> texto con la API web gratis de Google (es-MX). None si falla."""
        self.google_fallo = False
        if not audio:
            return None
        import speech_recognition as sr
        r = sr.Recognizer()
        r.operation_timeout = 10
        try:
            texto = r.recognize_google(sr.AudioData(subir_ganancia(audio), 16000, 2),
                                       language="es-MX")
            self.log(f"Google oyó: {texto}")
            return texto
        except sr.UnknownValueError:
            self.log("Google no entendió el audio")
        except Exception as e:  # sin internet, bloqueo, etc.
            self.google_fallo = True
            self.log(f"Google falló ({type(e).__name__}: {e})")
        return None

    def _pyttsx3(self):
        if self.tts is None:
            import pyttsx3
            self.tts = pyttsx3.init()
            for v in self.tts.getProperty("voices"):
                datos = (v.name + " " + v.id + " " + str(v.languages)).lower()
                if "spanish" in datos or "es-" in datos or "espa" in datos:
                    self.tts.setProperty("voice", v.id)
                    self.log(f"Voz de respaldo: {v.name}")
                    break
            self.tts.setProperty("rate", 175)
        return self.tts

    def _decir_edge(self, texto):
        """Voz neural de Microsoft (necesita internet). Reproduce el mp3 con MCI (winmm)."""
        import asyncio
        import tempfile
        import edge_tts
        fd, ruta = tempfile.mkstemp(suffix=".mp3", prefix="jarvis_")
        os.close(fd)
        try:
            asyncio.run(asyncio.wait_for(edge_tts.Communicate(texto, self.voz_edge, rate=self.voz_rate,
                                                                 pitch=self.voz_pitch).save(ruta), 8))
            self._tocar(ruta, "mpegvideo")
        finally:
            try:
                os.remove(ruta)
            except OSError:
                pass

    def log(self, msg):
        logging.info(msg)
        try:
            print(msg, flush=True)
        except Exception:  # pythonw no tiene consola
            pass

    def decir(self, texto):
        with self._voz_lock:
            self._decir(texto)

    def _decir(self, texto):
        self.log(f"Jarvis: {texto}")
        if not self.voz:
            return
        if self.motor_voz == "kokoro" and time.time() >= self.kokoro_falla_hasta:
            try:
                self._decir_kokoro(texto)
                return
            except Exception as e:
                self.log(f"Kokoro falló ({type(e).__name__}: {e}); uso edge-tts")
                self.kokoro_falla_hasta = time.time() + 300
        if time.time() >= self.edge_falla_hasta:
            try:
                self._decir_edge(texto)
                return
            except Exception as e:
                self.log(f"edge-tts falló ({type(e).__name__}: {e}); uso pyttsx3")
                self.edge_falla_hasta = time.time() + 300
        try:
            tts = self._pyttsx3()
            tts.say(texto)
            tts.runAndWait()
        except Exception as e:
            self.log(f"Error de voz: {e}")

    def suena_a_jarvis(self, palabra):
        """El modelo pequeño no conoce 'jarvis' y oye 'harris', 'y hardy', etc.
        shortcut: parecido de letras simple; si falla mucho, agrega lo que oye a
        palabras_activacion en config.json (mira 'Oído:' en jarvis.log)."""
        if palabra in self.activacion:
            return "exacta"
        f = sonido(palabra)
        nombre = sonido(" ".join(normalizar(self.nombre)))
        # nombres cortos ("leo") solo exactos: "video", "leon" o "lio" no lo activan
        if len(f) >= 4 and len(nombre) >= 4 and difflib.SequenceMatcher(None, f, nombre).ratio() >= 0.75:
            return "parecida"
        return None

    def quitar_activacion(self, palabras):
        """Devuelve la orden tras 'jarvis' ('' si solo dijo jarvis) o None si no lo dijo."""
        self.activacion_dudosa = False
        for i in range(min(3, len(palabras))):  # tolera 'oye leo', 'adios leo', 'buenos dias leo'
            if any(w not in ANTES_DEL_NOMBRE for w in palabras[:i]):
                break  # "yo leo un libro": 'leo' de leer, no es el nombre
            for n in (1, 2):  # 'y harris' -> 'yharris'
                tipo = self.suena_a_jarvis("".join(palabras[i:i + n]))
                if tipo:
                    self.activacion_dudosa = tipo == "parecida"
                    antes = [w for w in palabras[:i] if w not in RELLENO]
                    return " ".join(antes + palabras[i + n:])
        return None

    def ejecutar(self, orden):
        """Corre la orden. Devuelve False si Jarvis debe cerrarse."""
        orden = orden.strip()
        if self.re_youtube:
            orden = self.re_youtube.sub("youtube", orden)
        self.log(f"Orden: {orden!r}")
        for patron, accion in comandos.ORDENES:
            m = re.search(patron, orden)
            if m:
                self.log(f"-> {accion.__name__}")
                try:
                    return accion(self, m) is not False
                except Exception as e:
                    logging.exception("Fallo la acción")
                    self.decir("Algo falló con esa orden")
                    return True
        if getattr(self, "activacion_dudosa", False):
            self.log("Ignorado: sonó parecido a 'jarvis' pero no es una orden")
        elif self.google_fallo:
            self.decir("Sin internet no te entendí bien")
        else:  # ninguna orden fija encaja: la frase va a la IA
            if self.cerebro is None:
                import cerebro
                self.cerebro = cerebro.Cerebro(self)
            return self.cerebro.responder(self.texto or orden)
        return True

    def entender(self, audio, vosk_texto):
        """Google primero (entiende inglés). Sin internet: Vosk. Devuelve (texto, fuente)."""
        texto = self.reconocer_google(audio)
        if texto:
            return texto, "Google"
        if self.google_fallo and vosk_texto:
            texto = vosk_texto(audio)
            self.log(f"Vosk oyó (sin Google): {texto}")
            return texto, "Vosk"
        return "", "nadie"

    def atender(self, audio, vosk_texto=None, grabar_mas=None):
        """Vosk ya oyó 'Jarvis' en este audio. Entiende la orden y la ejecuta.
        Devuelve False si Jarvis debe cerrarse."""
        texto, fuente = self.entender(audio, vosk_texto)
        self.texto = texto
        palabras = normalizar(texto)
        orden = self.quitar_activacion(palabras)
        if orden is None:  # Google escribió "Jarvis" de otra forma o no lo oyó
            orden = " ".join(palabras)
            self.activacion_dudosa = True
        if not orden and texto and grabar_mas:  # solo dijo "Jarvis": escucha la orden
            audio = grabar_mas()
            if not audio:
                self.log("No dijo ninguna orden")
                return True
            texto, fuente = self.entender(audio, vosk_texto)
            self.texto = texto
            palabras = normalizar(texto)
            orden = self.quitar_activacion(palabras)
            if orden is None:
                orden = " ".join(palabras)
            self.activacion_dudosa = False
        if not orden:
            if self.google_fallo and not vosk_texto:
                self.decir("No tengo internet para entenderte")
            return True
        self.log(f"Entendido por {fuente}: {orden!r}")
        return self.ejecutar(orden)

    def procesar_frase(self, texto):
        """Frase completa: debe empezar con jarvis. Devuelve (seguir, espera_orden)."""
        self.texto = texto
        palabras = normalizar(texto)
        if not palabras:
            return True, False
        orden = self.quitar_activacion(palabras)
        if orden is None:
            logging.debug(f"Ignorado: {texto}")
            return True, False
        if not orden:
            return True, True  # solo dijo "jarvis": esperar la orden
        return self.ejecutar(orden), False


def cargar_modelo():
    import vosk
    vosk.SetLogLevel(-1)
    j_cfg = json.load(open(os.path.join(CARPETA, "config.json"), encoding="utf-8-sig"))
    ruta = os.path.join(CARPETA, j_cfg["modelo_vosk"])
    t = time.time()
    modelo = vosk.Model(ruta)
    logging.info(f"Modelo Vosk cargado en {time.time() - t:.1f}s")
    return vosk, modelo


def microfonos():
    """Lista de (índice, nombre) de los micrófonos."""
    import sounddevice as sd
    return [(i, d["name"]) for i, d in enumerate(sd.query_devices()) if d["max_input_channels"] > 0]


def elegir_microfono(j):
    """config 'microfono': null = el de Windows; número = índice; texto = parte del nombre."""
    elegido = j.config.get("microfono")
    if elegido is None or isinstance(elegido, int):
        return elegido
    for i, nombre in microfonos():
        if str(elegido).lower() in nombre.lower():
            return i
    j.log(f"No encontré el micrófono {elegido!r}; uso el de Windows")
    return None


def escuchar(j):
    """Vosk escucha siempre solo para oír 'Jarvis'. La orden se graba hasta que
    calles y se manda a Google (si no hay internet, la entiende Vosk)."""
    import audioop
    import collections
    import sounddevice as sd
    cfg = j.config.get("escucha", {})
    silencio_fin = cfg.get("silencio_fin_seg", 0.8)
    max_orden = cfg.get("max_orden_seg", 8)
    espera_voz = cfg.get("espera_voz_seg", 5)
    vosk, modelo = cargar_modelo()
    rec = vosk.KaldiRecognizer(modelo, TASA)
    cola = queue.Queue()
    umbral = [300]

    def callback(indata, frames, t, status):
        cola.put(bytes(indata))

    def vaciar():
        while not cola.empty():
            cola.get_nowait()

    def vosk_texto(audio):
        r = vosk.KaldiRecognizer(modelo, TASA)
        r.AcceptWaveform(audio)
        return json.loads(r.FinalResult()).get("text", "")

    def grabar_hasta_silencio(ya_hablando):
        """Del MISMO micrófono (Vosk en pausa). Corta tras silencio_fin de silencio.
        Devuelve (audio, hubo_voz)."""
        partes, hablo, callado, total = [], ya_hablando, 0.0, 0.0
        while total < max_orden:
            d = cola.get()
            partes.append(d)
            total += SEG_BLOQUE
            if audioop.rms(d, ANCHO) > umbral[0]:
                hablo, callado = True, 0.0
            else:
                callado += SEG_BLOQUE
            if hablo and callado >= silencio_fin:
                break
            if not hablo and total >= espera_voz:
                break
        return b"".join(partes), hablo

    def grabar_mas():
        audio, hablo = grabar_hasta_silencio(False)
        return audio if hablo else None

    def escuchar_orden():  # para "¿Qué canción?"
        vaciar()  # descarta la voz de Jarvis
        bip()
        return grabar_mas()

    j.escuchar_orden = escuchar_orden

    def vigilar_recordatorios():
        import threading
        while True:
            try:
                comandos.revisar_recordatorios(j)
            except Exception:
                logging.exception("Recordatorios")
            threading.Event().wait(15)

    import threading
    threading.Thread(target=vigilar_recordatorios, daemon=True).start()
    dispositivo = elegir_microfono(j)
    previo = collections.deque(maxlen=int(0.5 / SEG_BLOQUE))  # 0.5 s antes de la frase
    frase = bytearray()
    with sd.RawInputStream(samplerate=TASA, blocksize=BLOQUE, dtype="int16", channels=1,
                           device=dispositivo, callback=callback):
        nombre = sd.query_devices(dispositivo, "input")["name"]
        # calibra el ruido del cuarto: umbral = ruido x sensibilidad
        n = max(1, int(cfg.get("calibrar_seg", 1.5) / SEG_BLOQUE))
        niveles = sorted(audioop.rms(cola.get(), ANCHO) for _ in range(n))
        ruido = niveles[len(niveles) // 2]
        umbral[0] = max(ruido * cfg.get("sensibilidad", 2.5), cfg.get("umbral_minimo", 150))
        j.log(f"Micrófono: {nombre} | ruido {ruido} | umbral de voz {umbral[0]:.0f}")
        j.decir(f"{j.nombre} listo, señor")
        vaciar()
        while True:
            d = cola.get()
            if not frase:
                frase += b"".join(previo)
            frase += d
            previo.append(d)
            final = rec.AcceptWaveform(d)
            texto = json.loads(rec.Result()).get("text", "") if final \
                else json.loads(rec.PartialResult()).get("partial", "")
            if texto and j.quitar_activacion(normalizar(texto)) is not None:
                j.log(f"Vosk oyó: {texto}")
                bip()
                audio = bytes(frase)
                if not final:  # sigue hablando: graba hasta que calle
                    audio += grabar_hasta_silencio(True)[0]
                if not j.atender(audio, vosk_texto, grabar_mas):
                    break
                vaciar()  # que Vosk no oiga a Jarvis hablando
                rec.Reset()
                frase = bytearray()
                previo.clear()
            elif final:
                frase = bytearray()
            elif len(frase) > TASA * ANCHO * 20:  # shortcut: frases de más de 20 s se recortan
                frase = bytearray(frase[-TASA * ANCHO * 10:])


def main():
    ap = argparse.ArgumentParser(description="Jarvis-Leonel")
    ap.add_argument("--texto", help="frase de prueba en lugar del micrófono")
    ap.add_argument("--simular", action="store_true", help="no ejecuta RAMMap")
    ap.add_argument("--sin-voz", action="store_true", help="no habla, solo escribe")
    ap.add_argument("--probar-modelo", action="store_true")
    ap.add_argument("--listar-microfonos", action="store_true")
    a = ap.parse_args()

    if a.listar_microfonos:
        import sounddevice as sd
        defecto = sd.default.device[0]
        for i, nombre in microfonos():
            print(f"{i:3}  {nombre}{'   <- el de Windows' if i == defecto else ''}")
        print('\nPara elegir uno, en config.json: "microfono": 3  (número)  o  "microfono": "parte del nombre"')
        return 0

    if a.probar_modelo:
        vosk, modelo = cargar_modelo()
        rec = vosk.KaldiRecognizer(modelo, 16000)
        rec.AcceptWaveform(b"\x00\x00" * 16000)
        print("Modelo Vosk OK:", json.loads(rec.FinalResult()))
        return 0

    j = Jarvis(simular=a.simular, voz=not a.sin_voz)
    if a.texto is not None:
        seguir, esperar = j.procesar_frase(a.texto)
        if esperar:
            j.decir("Dime")
        elif j.quitar_activacion(normalizar(a.texto)) is None:
            j.log("Ignorado: la frase no empieza con 'Jarvis'")
        return 0
    import ctypes  # una sola copia de Jarvis a la vez (inicio automático + a mano)
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\JarvisLeonel")
    if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        j.log("Jarvis ya está abierto; no abro otro")
        return 0
    j.log("Iniciando Jarvis (micrófono)")
    try:
        escuchar(j)
    except Exception:
        logging.exception("Error fatal")
        raise
    j.log("Jarvis cerrado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
