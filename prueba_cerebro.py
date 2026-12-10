"""Prueba el cerebro IA con proveedores FALSOS: sin red, sin clave, sin sonido.
Uso: .venv\\Scripts\\python.exe prueba_cerebro.py"""
import json
import os
import tempfile
import types

import cerebro
import comandos
from jarvis import Jarvis

# Nada de sonido ni acciones reales
hecho = []
comandos.teclas = lambda combo: hecho.append(("teclas", combo))
comandos._bip = lambda: None
comandos._nivel_actual = lambda: 50
comandos._poner_volumen = lambda j, n, hablar=True: (hecho.append(("volumen", n)), max(0, min(100, n)))[1]
comandos._brillo_actual = lambda: 50
comandos._poner_brillo = lambda j, n, hablar=True: (hecho.append(("brillo", n)), max(0, min(100, n)))[1]
comandos.poner_cancion = lambda j, q: hecho.append(("cancion", q))
comandos.lanzar = lambda ruta: hecho.append(("lanzar", ruta))
respuesta_confirmar = {"v": True}
comandos.confirmar = lambda j, p: (hecho.append(("pregunta", p)), respuesta_confirmar["v"])[1]

carpeta = tempfile.mkdtemp(prefix="jarvis_prueba_")
j = Jarvis(simular=True, voz=False)
j.carpeta = carpeta  # memoria.json y clave.txt de prueba, no los reales
comandos.ARCHIVO_RECORDATORIOS = os.path.join(carpeta, "recordatorios.json")
dicho = []
decir_real = j.decir
j.decir = lambda t: (dicho.append(t), decir_real(t))

fallos = 0


def revisar(nombre, cond):
    global fallos
    print(("OK   " if cond else "FALLA") + " " + nombre)
    fallos += not cond


# ---------- Gemini falso ----------
def gemini_falso(guion):
    """guion: lista de respuestas; cada una es lista de partes de Gemini."""
    enviados = []

    def enviar(cuerpo):
        enviados.append(json.loads(json.dumps(cuerpo)))
        partes = guion.pop(0)
        return {"candidates": [{"content": {"role": "model", "parts": partes}}]}
    return cerebro.Gemini("x", "gemini-falso", enviar=enviar), enviados


def llamada(nombre, **args):
    return {"functionCall": {"name": nombre, "args": args, "id": "c1"}, "thoughtSignature": "firma"}


def preguntar(ia, texto):
    j.cerebro = cerebro.Cerebro(j, proveedor_falso=ia)
    dicho.clear()
    hecho.clear()
    return j.ejecutar(texto)


# 1. sin clave
j.cerebro = None
dicho.clear()
j.texto = "que es un agujero negro"
j.ejecutar("que es un agujero negro")
revisar("sin clave dice 'No tengo clave para la IA'", dicho == ["No tengo clave para la IA"])

# 2. órdenes fijas no llaman a la IA
ia, env = gemini_falso([])
j.texto = "sube el volumen"
preguntar(ia, "sube el volumen")
revisar("orden fija no usa la IA", env == [] and ("volumen", 60) in hecho)

# 3. pregunta simple: responde corto
ia, env = gemini_falso([[{"text": "Son las 3 de la tarde."}]])
j.texto = "qué hora es"
preguntar(ia, "que hora es")
revisar("pregunta simple: habla la respuesta", dicho == ["Son las 3 de la tarde."])
revisar("manda la hora y las herramientas",
        "[Ahora:" in env[0]["contents"][0]["parts"][0]["text"]
        and len(env[0]["tools"][0]["functionDeclarations"]) == len(cerebro.HERRAMIENTAS))

# 4. herramienta volumen exacto + "LISTO" no se dice
ia, env = gemini_falso([[llamada("volumen", accion="poner", porcentaje=35)], [{"text": "LISTO"}]])
j.texto = "deja el sonido bajito como en 35"
preguntar(ia, "deja el sonido bajito como en 35")
revisar("IA pone volumen al 35", ("volumen", 35) in hecho)
revisar("no dice LISTO", "LISTO" not in dicho)
fr = env[1]["contents"][-1]["parts"][0]["functionResponse"]
revisar("devuelve functionResponse con id y firma", fr["id"] == "c1"
        and env[1]["contents"][1]["parts"][0].get("thoughtSignature") == "firma")

# 5. subir 3 veces 5%
ia, _ = gemini_falso([[llamada("volumen", accion="subir", porcentaje=5, veces=3)], [{"text": "LISTO"}]])
preguntar(ia, "mas fuerte tres pasitos de 5")
revisar("sube 3 veces 5%", [h for h in hecho if h[0] == "volumen"] == [("volumen", 55), ("volumen", 60), ("volumen", 65)])

# 6. brillo bajar
ia, _ = gemini_falso([[llamada("brillo", accion="bajar")], [{"text": "LISTO"}]])
preguntar(ia, "me arde la vista")
revisar("baja brillo 10%", ("brillo", 40) in hecho)

# 7. calcular con símbolos
ia, _ = gemini_falso([[llamada("calcular", expresion="5*4+2")], [{"text": "LISTO"}]])
preguntar(ia, "el doble de diez y luego dos extra")
revisar("calcula 5*4+2 = 22", any(d.endswith("es 22") for d in dicho))

# 8. cerrar programa: pregunta; si dice no, no cierra
respuesta_confirmar["v"] = False
ia, env = gemini_falso([[llamada("cerrar_programa", programa="discord")], [{"text": "Ok, no lo cerré."}]])
preguntar(ia, "quita discord")
revisar("cerrar pide confirmación", ("pregunta", "¿Seguro que cierro discord? Di sí o no") in hecho)
revisar("si dice no: cancela", "Cancelado" in dicho
        and "no confirm" in env[1]["contents"][-1]["parts"][0]["functionResponse"]["response"]["resultado"])

# 9. modo juego y apagar piden confirmación
ia, _ = gemini_falso([[llamada("modo_juego", juego="outlast")], [{"text": "LISTO"}]])
preguntar(ia, "quiero jugar outlast")
revisar("modo juego pide confirmación", any(h[0] == "pregunta" and "modo juego" in h[1] for h in hecho))
respuesta_confirmar["v"] = True
ia, _ = gemini_falso([[llamada("apagar_jarvis")]])
seguir = preguntar(ia, "ya vete a dormir amigo")
revisar("apagar con sí: cierra Jarvis", seguir is False)

# 10. reiniciar usa la confirmación de reiniciar_pc (simulado)
ia, _ = gemini_falso([[llamada("reiniciar_pc")], [{"text": "LISTO"}]])
preguntar(ia, "dale un reinicio a la compu")
revisar("reiniciar pregunta", any(h[0] == "pregunta" and "reinicio" in h[1] for h in hecho))

# 11. canción, programa, carpeta, temporizador, recordatorio
ia, _ = gemini_falso([[llamada("poner_cancion", cancion="Sunflower Rex Orange County")], [{"text": "LISTO"}]])
preguntar(ia, "me antoja rex orange county, la del girasol")
revisar("pone canción", ("cancion", "sunflower rex orange county") in [(a, str(b).lower()) for a, b in hecho])
ia, _ = gemini_falso([[llamada("pausa_o_sigue")], [{"text": "LISTO"}]])
preguntar(ia, "detén eso un momento")
revisar("pausa = tecla playpause", ("teclas", "playpause") in hecho)
ia, _ = gemini_falso([[llamada("temporizador", segundos=90)], [{"text": "LISTO"}]])
preguntar(ia, "avísame en minuto y medio")
revisar("temporizador 90 s", any("minuto" in d for d in dicho))
for t in list(__import__("threading").enumerate()):
    if isinstance(t, __import__("threading").Timer):
        t.cancel()  # sin bips
ia, _ = gemini_falso([[llamada("recordatorio", cuando="en 20 minutos", que="sacar la ropa")], [{"text": "LISTO"}]])
preguntar(ia, "en veinte minutos tengo que sacar la ropa")
rec = json.load(open(comandos.ARCHIVO_RECORDATORIOS, encoding="utf-8"))
revisar("recordatorio guardado (archivo de prueba)", rec[-1]["que"] == "sacar la ropa")

# 12. herramienta inventada / falta dato
res, ok = cerebro.correr_herramienta(j, "borrar_disco", {})
revisar("herramienta inventada no existe", res == "Esa herramienta no existe")
res, ok = cerebro.correr_herramienta(j, "cerrar_programa", {})
revisar("falta dato: no hace nada", res.startswith("Falta"))

# 13. memoria: gustos y charlas, y borrar
ia, env = gemini_falso([[llamada("recordar_gusto", dato="le gusta el rock")], [{"text": "Anotado."}]])
preguntar(ia, "me gusta mucho el rock")
mem = cerebro.leer_memoria(j)
revisar("guarda gusto y charla", mem["gustos"] == ["le gusta el rock"] and mem["charlas"][-1]["jarvis"] == "Anotado.")
ia, env = gemini_falso([[{"text": "Rock."}]])
preguntar(ia, "que genero me gusta")
revisar("la memoria va en el sistema", "le gusta el rock" in env[0]["systemInstruction"]["parts"][0]["text"])
j.texto = "borra tu memoria"
j.ejecutar("borra tu memoria")
revisar("'borra tu memoria' la borra", not os.path.exists(os.path.join(carpeta, "memoria.json")))

# 14. error de red: no se cae
def enviar_roto(c):
    raise RuntimeError("sin red")
preguntar(cerebro.Gemini("x", "m", enviar=enviar_roto), "algo raro")
revisar("error de red: 'No pude hablar con la IA'", dicho == ["No pude hablar con la IA"])

# 15. clave: variable de entorno o clave.txt (no se imprime)
open(os.path.join(carpeta, "clave.txt"), "w").write("CLAVE-DE-PRUEBA\n")
revisar("lee clave.txt", cerebro.leer_clave(j, "gemini") == "CLAVE-DE-PRUEBA")
os.environ["GEMINI_API_KEY"] = "DE-VARIABLE"
revisar("variable de entorno primero", cerebro.leer_clave(j, "gemini") == "DE-VARIABLE")
del os.environ["GEMINI_API_KEY"]


# 16. Claude falso (mismo bucle, formato de Anthropic)
def bloque(**kw):
    return types.SimpleNamespace(**kw)


class ClienteFalso:
    def __init__(self, guion):
        self.guion, self.pedidos = guion, []
        self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(create=self.create))

    def create(self, **kw):
        self.pedidos.append(kw)
        return self.guion.pop(0)


cli = ClienteFalso([
    bloque(stop_reason="tool_use", content=[bloque(type="tool_use", id="t1", name="volumen",
                                                   input={"accion": "poner", "porcentaje": 20})]),
    bloque(stop_reason="end_turn", content=[bloque(type="text", text="LISTO")]),
])
preguntar(cerebro.Claude("x", "claude-opus-5-5", cliente=cli), "quiero todo quedito, como en 20")
revisar("Claude: pone volumen 20", ("volumen", 20) in hecho)
revisar("Claude: tool_result con id", cli.pedidos[1]["messages"][-1]["content"][0]["tool_use_id"] == "t1")
revisar("Claude: modelo y effort", cli.pedidos[0]["model"] == "claude-opus-5-5"
        and cli.pedidos[0]["output_config"] == {"effort": "low"})

print("\nTodo bien" if not fallos else f"\n{fallos} fallas")
