"""Cerebro IA de Jarvis (en la nube). Solo entra cuando ninguna orden fija encaja.

La IA solo puede usar HERRAMIENTAS: cada una arma una frase fija y la corre con la
misma función de comandos.py que usaría la orden por voz. No hay comandos libres.
"""
import datetime
import json
import logging
import os
import re
import urllib.error
import urllib.request

import comandos

MAX_VUELTAS = 5  # llamadas a herramientas por pregunta

SISTEMA = (
    "Te llamas {nombre}: eres un asistente de voz en una PC con Windows. Hablas español de México.\n"
    "Si te preguntan tu nombre, di que te llamas {nombre}.\n"
    "Tus respuestas se leen en voz alta: máximo 2 frases cortas, sin listas, sin emojis, sin markdown.\n"
    "Para actuar en la PC usa SOLO las herramientas que tienes. Si ninguna sirve, dilo en una frase.\n"
    "Las herramientas ya dicen en voz alta su resultado: después de usarlas no lo repitas; "
    "responde solo LISTO si no tienes nada nuevo que agregar.\n"
    "Si el usuario te cuenta un gusto o dato suyo que sirva después, guárdalo con recordar_gusto."
)


def _p(tipo, desc, **extra):
    return {"type": tipo, "description": desc, **extra}


# nombre: (descripción, parámetros, requeridos, función de comandos.py, armar frase, pregunta de confirmación)
HERRAMIENTAS = {
    "pausa_o_sigue": ("Pausa o sigue la música o el video que suena.", {}, [],
                      "pausa", lambda a: "pausa", None),
    "siguiente_cancion": ("Pasa a la siguiente canción.", {}, [], "siguiente", lambda a: "siguiente", None),
    "cancion_anterior": ("Regresa a la canción anterior.", {}, [], "anterior", lambda a: "anterior", None),
    "que_suena": ("Dice qué canción está sonando.", {}, [], "que_suena", lambda a: "que suena", None),
    "salida_audio": ("Cambia por dónde sale el sonido.",
                     {"dispositivo": _p("string", "audifonos, bocinas, o vacío para el siguiente")}, [],
                     "salida_audio", lambda a: f"salida {a.get('dispositivo', '')}", None),
    "cerrar_programa": ("Cierra un programa a la fuerza (finalizar tarea).",
                        {"programa": _p("string", "nombre del programa, ej. discord")}, ["programa"],
                        "cerrar_programa", lambda a: f"cierra {a['programa']}",
                        lambda a: f"¿Seguro que cierro {a['programa']}? Di sí o no"),
    "minimizar_todo": ("Minimiza todas las ventanas.", {}, [], "minimizar_todo", lambda a: "minimiza todo", None),
    "captura_pantalla": ("Toma una captura de pantalla.", {}, [], "captura", lambda a: "captura", None),
    "bloquear_pc": ("Bloquea la PC.", {}, [], "bloquear", lambda a: "bloquea la pc", None),
    "reiniciar_pc": ("Reinicia la PC (pide confirmación por voz).", {}, [],
                     "reiniciar_pc", lambda a: "reinicia la pc", None),  # reiniciar_pc ya pregunta
    "volumen": ("Cambia el volumen. subir/bajar usan pasos de 10% salvo que digas porcentaje; poner lo deja exacto.",
                {"accion": _p("string", "subir, bajar o poner", enum=["subir", "bajar", "poner"]),
                 "porcentaje": _p("integer", "cuánto subir/bajar, o el nivel exacto con poner"),
                 "veces": _p("integer", "cuántas veces repetir subir/bajar")}, ["accion"],
                "_volumen", lambda a: _frase_nivel("volumen", a), None),
    "brillo": ("Cambia el brillo de la pantalla, igual que el volumen.",
               {"accion": _p("string", "subir, bajar o poner", enum=["subir", "bajar", "poner"]),
                "porcentaje": _p("integer", "cuánto subir/bajar, o el nivel exacto con poner"),
                "veces": _p("integer", "cuántas veces repetir subir/bajar")}, ["accion"],
               "_brillo", lambda a: _frase_nivel("brillo", a), None),
    "silencio": ("Silencia o quita el silencio de la PC.",
                 {"activar": _p("boolean", "true = silenciar, false = quitar silencio")}, ["activar"],
                 "_silencio", lambda a: "silencio" if a.get("activar", True) else "quita el silencio", None),
    "calcular": ("Dice en voz alta una cuenta con + - * / (sin paréntesis; respeta el orden normal).",
                 {"expresion": _p("string", "ej. 25*4 o 100/8+3")}, ["expresion"],
                 "calcular", lambda a: f"calcula {a['expresion']}", None),
    "temporizador": ("Pone un temporizador.", {"segundos": _p("integer", "duración total en segundos")},
                     ["segundos"], "temporizador", lambda a: f"temporizador de {int(a['segundos'])} segundos", None),
    "recordatorio": ("Guarda un recordatorio para una hora.",
                     {"cuando": _p("string", "en español: 'a las 5 de la tarde', 'en 20 minutos', "
                                             "'mañana a las 8 de la mañana'"),
                      "que": _p("string", "qué recordar")}, ["cuando", "que"],
                     "recordatorio", lambda a: f"recuerdame {a['cuando']} {a['que']}", None),
    "mis_recordatorios": ("Lee los recordatorios pendientes.", {}, [],
                          "mis_recordatorios", lambda a: "mis recordatorios", None),
    "mutear_discord": ("Silencia o activa el micrófono en Discord.", {}, [],
                       "mutear_discord", lambda a: "mutea discord", None),
    "grabar_obs": ("Empieza o para la grabación de OBS.",
                   {"accion": _p("string", "empezar o parar", enum=["empezar", "parar"])}, ["accion"],
                   "_obs", lambda a: "deja de grabar" if a.get("accion") == "parar" else "empieza a grabar", None),
    "poner_cancion": ("Busca y pone una canción en YouTube Music.",
                      {"cancion": _p("string", "nombre de la canción y artista")}, ["cancion"],
                      "musica", lambda a: f"pon {a['cancion']}", None),
    "abrir_programa": ("Abre un programa o juego instalado (o YouTube Music).",
                       {"nombre": _p("string", "nombre del programa, ej. discord, steam")}, ["nombre"],
                       "_abrir", lambda a: f"abre {a['nombre']}", None),
    "abrir_carpeta": ("Abre una carpeta: descargas, documentos, escritorio, imágenes, videos, música, disco C.",
                      {"lugar": _p("string", "nombre de la carpeta")}, ["lugar"],
                      "abrir_programa", lambda a: f"abre la carpeta de {a['lugar']}", None),
    "buscar_archivo": ("Busca archivos con el Explorador.",
                       {"nombre": _p("string", "qué buscar"),
                        "lugar": _p("string", "carpeta donde buscar (opcional)")}, ["nombre"],
                       "buscar_archivo",
                       lambda a: f"busca {a['nombre']}" + (f" en {a['lugar']}" if a.get("lugar") else ""), None),
    "modo_juego": ("Cierra programas, limpia la RAM y abre un juego.",
                   {"juego": _p("string", "nombre del juego")}, ["juego"],
                   "modo_juego", lambda a: f"modo juego {a['juego']}",
                   lambda a: f"¿Seguro que activo el modo juego con {a['juego']}? Di sí o no"),
    "buenos_dias": ("Saludo de la mañana: hora, día, clima y recordatorios de hoy.", {}, [],
                    "buenos_dias", lambda a: "buenos dias", None),
    "clima": ("Dice el clima de hoy en Comayagua o San Sebastián (Honduras).",
              {"ciudad": _p("string", "comayagua o san sebastian; vacío = preguntar")}, [],
              "clima", lambda a: f"clima {a.get('ciudad', '')}", None),
    # estas tres ya preguntan "¿Seguro?" dentro de comandos.py
    "apagar_pc": ("Apaga la PC (pide confirmación por voz).", {}, [], "apagar_pc", lambda a: "apaga la pc", None),
    "suspender_pc": ("Suspende la PC (pide confirmación por voz).", {}, [],
                     "suspender_pc", lambda a: "suspende la pc", None),
    "hibernar_pc": ("Hiberna la PC (pide confirmación por voz).", {}, [],
                    "hibernar_pc", lambda a: "hiberna la pc", None),
    "modo_energia": ("Cambia el modo de energía de Windows; así la laptop calienta menos o más y "
                     "los ventiladores suenan menos o más.",
                     {"modo": _p("string", "silencioso, equilibrado o rendimiento",
                                 enum=["silencioso", "equilibrado", "rendimiento"])}, ["modo"],
                     "modo_energia", lambda a: f"modo {a['modo']}", None),
    "limpiar_ram": ("Limpia la memoria RAM con RAMMap.", {}, [], "limpiar_ram", lambda a: "limpia la ram", None),
    "apagar_jarvis": ("Te cierras tú (el asistente), no la PC.", {}, [], "apagar", lambda a: "apagate",
                      lambda a: "¿Seguro que me apago? Di sí o no"),
    "recordar_gusto": ("Guarda en la memoria un gusto o dato del usuario.",
                       {"dato": _p("string", "el gusto o dato, corto")}, ["dato"], None, None, None),
}

# Una herramienta puede llegar a varias funciones (subir/bajar/poner): se acepta cualquiera del grupo.
GRUPOS = {
    "_volumen": {"subir_volumen", "bajar_volumen", "volumen_a"},
    "_brillo": {"subir_brillo", "bajar_brillo", "brillo_a"},
    "_silencio": {"silencio", "quitar_silencio"},
    "_obs": {"obs_grabar", "obs_parar"},
    "_abrir": {"abrir_programa", "musica"},
}


def _frase_nivel(que, a):
    acc, n, veces = a.get("accion"), a.get("porcentaje"), a.get("veces")
    if acc == "poner":
        return f"{que} al {int(n or 50)}%"
    frase = f"{'sube' if acc == 'subir' else 'baja'} el {que}"
    if veces:
        frase += f" {int(veces)} veces"
    if n:
        frase += f" {int(n)}%"
    return frase


# ---------- Memoria corta ----------
def _ruta_memoria(j):
    return os.path.join(j.carpeta, "memoria.json")


def leer_memoria(j):
    try:
        with open(_ruta_memoria(j), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"charlas": [], "gustos": []}


def guardar_memoria(j, mem):
    with open(_ruta_memoria(j), "w", encoding="utf-8") as f:
        json.dump(mem, f, ensure_ascii=False, indent=1)


def borrar_memoria(j):
    try:
        os.remove(_ruta_memoria(j))
    except OSError:
        pass


# ---------- Clave ----------
VARIABLES = {"gemini": "GEMINI_API_KEY", "claude": "ANTHROPIC_API_KEY"}


def leer_clave(j, proveedor):
    """Variable de entorno o clave.txt (primera línea). Nunca se imprime ni se guarda en el log."""
    clave = os.environ.get(VARIABLES[proveedor], "").strip()
    if not clave:
        try:
            with open(os.path.join(j.carpeta, "clave.txt"), encoding="utf-8-sig") as f:
                clave = f.readline().strip()
        except OSError:
            pass
    return clave or None


# ---------- Ejecutar una herramienta ----------
def correr_herramienta(j, nombre, args):
    """Devuelve (resultado para la IA, seguir). Lo que Jarvis dice se guarda en el resultado."""
    if nombre not in HERRAMIENTAS:
        return "Esa herramienta no existe", True
    _, props, req, destino, armar, pregunta = HERRAMIENTAS[nombre]
    args = {k: v for k, v in (args or {}).items() if k in props and v not in (None, "")}
    faltan = [r for r in req if r not in args]
    if faltan:
        return f"Falta: {', '.join(faltan)}", True
    if nombre == "recordar_gusto":
        mem = leer_memoria(j)
        mem["gustos"] = (mem["gustos"] + [str(args["dato"])[:200]])[-30:]
        guardar_memoria(j, mem)
        return "Guardado", True
    if pregunta and not comandos.confirmar(j, pregunta(args)):
        j.decir("Cancelado")
        return "El usuario no confirmó; no se hizo", True
    frase_original = armar(args)
    frase = re.sub(r"[^\w% ]+", " ", comandos._normal(frase_original)).strip()
    frase = re.sub(r" +", " ", frase)
    validas = GRUPOS.get(destino, {destino})
    for patron, accion in comandos.ORDENES:
        if accion.__name__ not in validas:
            continue
        m = re.search(patron, frase)
        if not m:
            continue
        j.log(f"IA -> {nombre} {args} -> {accion.__name__}({frase!r})")
        dicho = []
        decir = j.decir
        j.decir = lambda t: (dicho.append(t), decir(t))  # la herramienta habla; la IA lo sabe
        texto = j.texto
        j.texto = frase_original  # la calculadora lee los símbolos del texto original
        try:
            seguir = accion(j, m) is not False
        except Exception as e:
            logging.exception("Falló la herramienta")
            return f"Error: {type(e).__name__}", True
        finally:
            j.decir = decir
            j.texto = texto
        return ("Hecho. Dijiste en voz alta: " + " / ".join(dicho)) if dicho else "Hecho", seguir
    return f"No pude armar la orden ({frase!r})", True


# ---------- Proveedores ----------
def _esquema(props, req):
    return {"type": "object", "properties": props, "required": req}


class Gemini:
    """API REST de Gemini (Google AI Studio) con function calling. urllib, sin paquetes extra."""
    URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"

    def __init__(self, clave, modelo, enviar=None, respaldo=None):
        self.clave, self.modelo, self.respaldo = clave, modelo, respaldo
        self.enviar = enviar or self._enviar  # las pruebas pasan un enviar falso
        self.decl = [{"name": n, "description": d, "parameters": _esquema(p, r)} if p else
                     {"name": n, "description": d}
                     for n, (d, p, r, *_) in HERRAMIENTAS.items()]

    def _enviar(self, cuerpo):
        respaldo = [self.respaldo] if isinstance(self.respaldo, str) else list(self.respaldo or [])
        modelos = [self.modelo] + respaldo
        for i, modelo in enumerate(modelos):
            req = urllib.request.Request(self.URL.format(modelo), data=json.dumps(cuerpo).encode(),
                                         headers={"Content-Type": "application/json",
                                                  "x-goog-api-key": self.clave}, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                detalle = e.read().decode("utf-8", "replace")[:300]
                if e.code in (429, 500, 503) and i + 1 < len(modelos):
                    logging.info(f"Gemini {modelo} ocupado ({e.code}); pruebo {modelos[i + 1]}")
                    continue  # modelo lleno o sin cuota: el de respaldo
                raise RuntimeError(f"Gemini HTTP {e.code}: {detalle}") from None
            except TimeoutError:
                if i + 1 < len(modelos):
                    logging.info(f"Gemini {modelo} tardó mucho; pruebo {modelos[i + 1]}")
                    continue
                raise

    def responder(self, sistema, texto, correr):
        contenidos = [{"role": "user", "parts": [{"text": texto}]}]
        seguir = True
        for _ in range(MAX_VUELTAS):
            r = self.enviar({"systemInstruction": {"parts": [{"text": sistema}]},
                             "contents": contenidos,
                             "tools": [{"functionDeclarations": self.decl}],
                             "generationConfig": {"maxOutputTokens": 1024}})
            cand = (r.get("candidates") or [{}])[0]
            contenido = cand.get("content") or {"role": "model", "parts": []}
            partes = contenido.get("parts", [])
            llamadas = [p["functionCall"] for p in partes if "functionCall" in p]
            if not llamadas:
                return " ".join(p.get("text", "") for p in partes).strip(), seguir
            contenidos.append(contenido)  # tal cual: Gemini pide sus firmas de vuelta
            respuestas = []
            for c in llamadas:
                res, ok = correr(c.get("name"), c.get("args"))
                seguir = seguir and ok
                fr = {"name": c.get("name"), "response": {"resultado": res}}
                if c.get("id"):
                    fr["id"] = c["id"]
                respuestas.append({"functionResponse": fr})
            contenidos.append({"role": "user", "parts": respuestas})
            if not seguir:
                return "", False
        return "", seguir


class Claude:
    """API de Anthropic con el SDK oficial (anthropic)."""

    def __init__(self, clave, modelo, cliente=None):
        if cliente is None:
            import anthropic
            cliente = anthropic.Anthropic(api_key=clave, timeout=30, max_retries=1)
        self.cliente, self.modelo = cliente, modelo
        self.tools = [{"name": n, "description": d, "input_schema": _esquema(p, r)}
                      for n, (d, p, r, *_) in HERRAMIENTAS.items()]

    def responder(self, sistema, texto, correr):
        mensajes = [{"role": "user", "content": texto}]
        seguir = True
        for _ in range(MAX_VUELTAS):
            r = self.cliente.beta.messages.create(
                model=self.modelo, max_tokens=4000, system=sistema, tools=self.tools,
                messages=mensajes, output_config={"effort": "low"},
                betas=["server-side-fallback-2026-07-01"], fallbacks="default")
            if r.stop_reason == "refusal":
                return "No puedo ayudar con eso", seguir
            usos = [b for b in r.content if b.type == "tool_use"]
            if not usos:
                return " ".join(b.text for b in r.content if b.type == "text").strip(), seguir
            mensajes.append({"role": "assistant", "content": r.content})
            resultados = []
            for b in usos:
                res, ok = correr(b.name, b.input)
                seguir = seguir and ok
                resultados.append({"type": "tool_result", "tool_use_id": b.id, "content": res})
            mensajes.append({"role": "user", "content": resultados})
            if not seguir:
                return "", False
        return "", seguir


MODELOS = {"gemini": "gemini-4-hydrogen", "claude": "claude-opus-5-5"}


class Cerebro:
    def __init__(self, j, proveedor_falso=None):
        self.j = j
        conf = j.config.get("cerebro", {})
        self.proveedor = conf.get("proveedor", "gemini")
        self.modelo = conf.get("modelos", {}).get(self.proveedor, MODELOS.get(self.proveedor))
        self.max_charlas = conf.get("memoria_charlas", 10)
        self.ia = proveedor_falso  # pruebas: un Gemini/Claude con transporte falso
        self.error_clave = False

    def _ia(self):
        if self.ia is None:
            clave = leer_clave(self.j, self.proveedor) if self.proveedor in VARIABLES else None
            if not clave:
                return None
            if self.proveedor == "claude":
                self.ia = Claude(clave, self.modelo)
            else:
                respaldo = self.j.config.get("cerebro", {}).get("modelos", {}).get("gemini_respaldo")
                self.ia = Gemini(clave, self.modelo, respaldo=respaldo)
        return self.ia

    def _sistema(self):
        mem = leer_memoria(self.j)
        s = SISTEMA.format(nombre=self.j.nombre)
        if mem["gustos"]:
            s += "\nDatos del usuario: " + "; ".join(mem["gustos"])
        if mem["charlas"]:
            s += "\nÚltimas charlas:\n" + "\n".join(
                f"- Usuario: {c['usuario']} | Tú: {c['jarvis']}" for c in mem["charlas"])
        return s

    def responder(self, texto):
        """Devuelve False si Jarvis debe cerrarse."""
        ia = self._ia()
        if ia is None:
            self.j.decir("No tengo clave para la IA")
            return True
        ahora = datetime.datetime.now().strftime("%A %d de %B de %Y, %H:%M")
        try:
            respuesta, seguir = ia.responder(self._sistema(), f"[Ahora: {ahora}] {texto}",
                                             lambda n, a: correr_herramienta(self.j, n, a))
        except Exception as e:
            self.j.log(f"IA falló ({type(e).__name__}: {e})")
            self.j.decir("No pude hablar con la IA")
            return True
        respuesta = re.sub(r"[*#_`]", "", respuesta or "").strip()
        if respuesta and respuesta.upper().strip(" .") != "LISTO":
            self.j.decir(respuesta)
        mem = leer_memoria(self.j)
        mem["charlas"] = (mem["charlas"] + [{"usuario": texto[:200], "jarvis": respuesta[:200]}])[-self.max_charlas:]
        guardar_memoria(self.j, mem)
        return seguir
