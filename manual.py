"""Genera Manual-Jarvis.pdf desde el código real.
Antes de escribir, revisa que cada frase del manual llegue a su orden (ruteo simulado).
Uso: .venv\\Scripts\\python.exe manual.py"""
import os
import re
import sys

import cerebro
import comandos
from jarvis import CARPETA, Jarvis, normalizar

j = Jarvis(simular=True, voz=False)
AT = {k: v.upper().replace("CTRL", "Ctrl").replace("SHIFT", "Shift") for k, v in j.config["atajos"].items()}

# (título, nota bajo la tabla, filas). Fila: (lo que dices, lo que hace, [frases de prueba], función esperada)
# función None = no es orden fija: va a la IA.
GRUPOS = [
    ("Volumen", "Sin número sube o baja 10%.", [
        ("Leo, sube el volumen / baja el volumen", "+10% / -10%",
         ["sube el volumen", "baja el volumen"], None),
        ("Leo, sube el volumen 3 veces", "+10% tres veces", ["sube el volumen 3 veces"], "subir_volumen"),
        ("Leo, sube el volumen 25%", "+25%", ["sube el volumen 25%"], "subir_volumen"),
        ("Leo, volumen al 45%", "lo deja en 45%", ["volumen al 45%"], "volumen_a"),
        ("Leo, silencio", "silencia la PC", ["silencio"], "silencio"),
        ("Leo, quita el silencio", "vuelve el sonido", ["quita el silencio"], "quitar_silencio"),
        ("Leo, salida audífonos / salida bocinas", "cambia por dónde suena",
         ["salida audifonos", "salida bocinas"], "salida_audio"),
    ]),
    ("Música y YouTube Music", "Usa tu app de YouTube Music de la barra de tareas.", [
        ("Leo, pon Sunflower de Rex Orange County", "busca y pone la canción",
         ["pon sunflower de rex orange county"], "musica"),
        ("Leo, pon música", "pregunta \"¿Qué canción?\"", ["pon musica"], "musica"),
        ("Leo, abre YouTube Music", "abre la app", ["abre youtube music"], "musica"),
        ("Leo, pausa / sigue", "pausa o sigue", ["pausa", "sigue"], "pausa"),
        ("Leo, siguiente / otra canción", "la que sigue", ["siguiente", "otra cancion"], "siguiente"),
        ("Leo, anterior", "la de antes", ["anterior"], "anterior"),
        ("Leo, ¿qué suena?", "dice canción y artista", ["que suena"], "que_suena"),
    ]),
    ("Programas y juegos", "Abre todo lo que tenga ícono en la barra, el Inicio o el Escritorio.", [
        ("Leo, abre Discord / abre Steam", "abre el programa", ["abre discord", "abre steam"], "abrir_programa"),
        ("Leo, abre la calculadora / el bloc de notas", "abre el programa",
         ["abre la calculadora", "abre el bloc de notas"], "abrir_programa"),
        ("Leo, abre Omen / el control de ventiladores", "abre OMEN Gaming Hub",
         ["abre omen", "abre el control de ventiladores"], "abrir_programa"),
        ("Leo, cierra Discord", "lo cierra a la fuerza (no guarda)", ["cierra discord"], "cerrar_programa"),
        ("Leo, modo juego", "pregunta \"¿Qué juego?\", limpia la RAM y lo abre", ["modo juego"], "modo_juego"),
        ("Leo, modo juego Outlast", "directo con ese juego", ["modo juego outlast"], "modo_juego"),
    ]),
    ("Carpetas y archivos", "Conoce: descargas, documentos, escritorio, imágenes, videos, música, OneDrive, disco C.", [
        ("Leo, abre el explorador de archivos", "abre el Explorador",
         ["abre el explorador de archivos"], "abrir_programa"),
        ("Leo, abre descargas / abre la carpeta de videos", "abre esa carpeta",
         ["abre descargas", "abre la carpeta de videos"], "abrir_programa"),
        ("Leo, busca tarea", "busca \"tarea\" en tu carpeta", ["busca tarea"], "buscar_archivo"),
        ("Leo, busca el archivo informe en descargas", "busca en Descargas",
         ["busca el archivo informe en descargas"], "buscar_archivo"),
    ]),
    ("Ventanas y pantalla", "", [
        ("Leo, minimiza todo / muestra el escritorio", "minimiza las ventanas",
         ["minimiza todo", "muestra el escritorio"], "minimizar_todo"),
        ("Leo, captura de pantalla", "la guarda en Imágenes", ["captura de pantalla"], "captura"),
        ("Leo, sube el brillo / baja el brillo 2 veces", "igual que el volumen",
         ["sube el brillo", "baja el brillo 2 veces"], None),
        ("Leo, brillo al 40%", "lo deja en 40%", ["brillo al 40%"], "brillo_a"),
    ]),
    ("Energía y ventiladores",
     "Son los modos de energía de Windows. No mueven los ventiladores directo: cambian cuánto calienta "
     "la laptop. El modo real de ventiladores está en OMEN Gaming Hub.", [
        ("Leo, modo silencioso / modo ahorro", "máxima eficiencia", ["modo silencioso", "modo ahorro"],
         "modo_energia"),
        ("Leo, modo equilibrado / modo normal", "equilibrado", ["modo equilibrado", "modo normal"],
         "modo_energia"),
        ("Leo, modo rendimiento / modo turbo / ventiladores al máximo", "máximo rendimiento",
         ["modo rendimiento", "modo turbo", "ventiladores al maximo"], "modo_energia"),
    ]),
    ("Bloquear, apagar y RAM", "", [
        ("Leo, bloquea la PC", "bloquea", ["bloquea la pc"], "bloquear"),
        ("Leo, reinicia la PC", "pregunta \"¿Seguro?\" y reinicia", ["reinicia la pc"], "reiniciar_pc"),
        ("Leo, apaga la PC", "pregunta \"¿Seguro?\" y apaga", ["apaga la pc"], "apagar_pc"),
        ("Leo, suspende la PC", "pregunta \"¿Seguro?\" y suspende", ["suspende la pc"], "suspender_pc"),
        ("Leo, hiberna la PC", "pregunta \"¿Seguro?\" e hiberna", ["hiberna la pc"], "hibernar_pc"),
        ("Leo, limpia la RAM", "vacía la RAM con RAMMap", ["limpia la ram"], "limpiar_ram"),
        ("Leo, apágate / adiós Leo", "cierra Leo", ["apagate", "adios leo"], "apagar"),
    ]),
    ("Temporizadores y recordatorios",
     "Los recordatorios se guardan y te avisan aunque cierres Leo. Los temporizadores no.", [
        ("Leo, temporizador de 10 minutos", "avisa con bips y voz", ["temporizador de 10 minutos"],
         "temporizador"),
        ("Leo, recuérdame a las 5 estudiar", "avisa a las 5", ["recuerdame a las 5 estudiar"], "recordatorio"),
        ("Leo, recuérdame en 20 minutos sacar la ropa", "avisa en 20 minutos",
         ["recuerdame en 20 minutos sacar la ropa"], "recordatorio"),
        ("Leo, mis recordatorios", "los lee", ["mis recordatorios"], "mis_recordatorios"),
    ]),
    ("Buenos días, clima y cuentas", "El clima es de Comayagua o San Sebastián (Comayagua).", [
        ("Leo, buenos días", "hora, día, clima y recordatorios de hoy", ["buenos dias"], "buenos_dias"),
        ("Leo, ¿cómo está el clima en San Sebastián?", "el clima de hoy allá",
         ["como esta el clima en san sebastian"], "clima"),
        ("Leo, ¿va a llover?", "pregunta la ciudad y dice el clima", ["va a llover"], "clima"),
        ("Leo, cuánto es 25 por 4", "dice 100", ["cuanto es 25 por 4"], "calcular"),
        ("Leo, cuánto es 100 entre 8", "dice 12.5", ["cuanto es 100 entre 8"], "calcular"),
    ]),
    ("Discord y OBS",
     f"Pon estos atajos una vez. Discord: Ajustes > Atajos de teclado > Activar/desactivar silencio = "
     f"{AT['discord_mute']}. OBS: Ajustes > Atajos > Iniciar grabación = {AT['obs_grabar']} y "
     f"Detener grabación = {AT['obs_parar']}.", [
        ("Leo, mutea Discord", f"silencia tu micrófono ({AT['discord_mute']})", ["mutea discord"],
         "mutear_discord"),
        ("Leo, empieza a grabar", f"OBS graba ({AT['obs_grabar']}); si está cerrado lo abre grabando",
         ["empieza a grabar"], "obs_grabar"),
        ("Leo, deja de grabar", f"OBS para ({AT['obs_parar']})", ["deja de grabar"], "obs_parar"),
    ]),
    ("Preguntas a la IA y memoria",
     "Si ninguna orden encaja, la frase va a la IA (Gemini). La IA solo usa las órdenes de este manual.", [
        ("Leo, ¿qué es un agujero negro?", "contesta corto", ["que es un agujero negro"], None),
        ("Leo, me arde la vista", "la IA baja el brillo", ["me arde la vista"], None),
        ("Leo, la laptop suena mucho", "la IA pone el modo silencioso", ["la laptop suena mucho"], None),
        ("Leo, me gusta el rock", "lo guarda en su memoria", ["me gusta el rock"], None),
        ("Leo, borra tu memoria", "olvida charlas y gustos", ["borra tu memoria"], "borrar_memoria"),
    ]),
    ("Voz", "Alex (Kokoro) va en tu PC, sin internet; si falla, Leo usa Álvaro. "
            "Álvaro: España, tipo mayordomo. Normal: Jorge (México). Las dos últimas usan internet.", [
        ("Leo, cambia de voz", "pasa a la siguiente: Alex → Álvaro → normal", ["cambia de voz"], "cambiar_voz"),
        ("Leo, pon la voz de Alex", "voz Alex (la de siempre)", ["pon la voz de alex"], "cambiar_voz"),
        ("Leo, pon la voz de Álvaro", "voz de mayordomo", ["pon la voz de alvaro"], "cambiar_voz"),
        ("Leo, usa la voz normal", "pone la voz de Jorge", ["usa la voz normal"], "cambiar_voz"),
    ]),
]
# filas con varias órdenes (subir/bajar): la esperada por frase
POR_FRASE = {"sube el volumen": "subir_volumen", "baja el volumen": "bajar_volumen",
             "sube el brillo": "subir_brillo", "baja el brillo 2 veces": "bajar_brillo"}


def ruta(frase):
    orden = " ".join(normalizar(frase))
    if j.re_youtube:
        orden = j.re_youtube.sub("youtube", orden)
    return next((a.__name__ for p, a in comandos.ORDENES if re.search(p, orden)), None)


def revisar():
    fallos = []
    for _, _, filas in GRUPOS:
        for dices, _, pruebas, esperada in filas:
            for p in pruebas:
                quiere = POR_FRASE.get(p, esperada)
                if ruta(p) != quiere:
                    fallos.append(f"{p!r} -> {ruta(p)} (esperaba {quiere})")
    cubiertas = {POR_FRASE.get(p, e) for _, _, fs in GRUPOS for _, _, ps, e in fs for p in ps}
    sin_manual = {a.__name__ for _, a in comandos.ORDENES} - cubiertas
    return fallos, sin_manual


def pdf(destino):
    from fpdf import FPDF
    from fpdf.fonts import FontFace

    AZUL, GRIS = (31, 78, 121), (90, 90, 90)
    p = FPDF(format="Letter")
    p.set_margins(18, 16, 18)
    p.set_auto_page_break(True, 16)
    fuentes = r"C:\Windows\Fonts"
    p.add_font("Segoe", "", os.path.join(fuentes, "segoeui.ttf"))
    p.add_font("Segoe", "B", os.path.join(fuentes, "segoeuib.ttf"))
    p.set_title("Manual de Leo")

    def titulo(t):
        p.ln(3)
        p.set_font("Segoe", "B", 15)
        p.set_text_color(*AZUL)
        p.cell(0, 9, t, new_x="LMARGIN", new_y="NEXT")
        p.set_draw_color(*AZUL)
        p.line(p.l_margin, p.get_y(), p.w - p.r_margin, p.get_y())
        p.ln(2)
        p.set_text_color(0, 0, 0)

    def texto(t, tam=11, color=(0, 0, 0)):
        p.set_font("Segoe", "", tam)
        p.set_text_color(*color)
        p.multi_cell(0, 5.6, t, new_x="LMARGIN", new_y="NEXT")
        p.set_text_color(0, 0, 0)

    def tabla(filas, cabeza=("Dices", "Hace")):
        p.set_font("Segoe", "", 10.5)
        with p.table(col_widths=(58, 42), line_height=6.2, text_align="LEFT",
                     headings_style=FontFace(emphasis="B", color=(255, 255, 255), fill_color=AZUL),
                     cell_fill_color=(238, 244, 250), cell_fill_mode="ROWS", borders_layout="HORIZONTAL_LINES",
                     first_row_as_headings=True) as t:
            for fila in [cabeza] + list(filas):
                r = t.row()
                for c in fila:
                    r.cell(c)
        p.ln(2)

    # Portada + índice
    p.add_page()
    p.set_font("Segoe", "B", 30)
    p.set_text_color(*AZUL)
    p.cell(0, 16, "Manual de Leo", new_x="LMARGIN", new_y="NEXT")
    texto("Tu asistente de voz. Todas sus órdenes, en una sola guía.", 13, GRIS)
    p.ln(4)
    titulo("Índice")
    indice = ["1. Abrir y cerrar Leo", "2. Cómo hablarle", "3. Todas las órdenes"] + \
             [f"     {g[0]}" for g in GRUPOS] + \
             ["4. Qué pide \"¿Seguro?\"", "5. La clave de la IA", "6. Problemas comunes"]
    texto("\n".join(indice))

    titulo("1. Abrir y cerrar Leo")
    tabla([
        ("Ícono Jarvis (Escritorio o menú Inicio)", "abre Leo, sin ventana"),
        ("Ícono Detener Jarvis", "cierra Leo"),
        ("Decir \"Leo, apágate\"", "cierra Leo"),
        ("Prender la PC", "Leo se abre solo, como administrador"),
    ], ("Haces", "Pasa"))
    texto("Solo se abre una copia a la vez. Al abrir dice \"Leo listo, señor\".\n"
          "Los íconos, la carpeta y la tarea de inicio se siguen llamando Jarvis: es normal.")

    titulo("2. Cómo hablarle")
    texto("1. Di \"Leo\" y la orden, todo seguido: \"Leo, pon música\".\n"
          "2. O di solo \"Leo\", espera el bip y di la orden (tienes 5 segundos).\n"
          "3. Habla normal, a menos de un metro del micrófono.\n"
          "4. Al abrir Leo, quédate callado 2 segundos: mide el ruido del cuarto.\n"
          "5. \"Leo\" va al inicio (o tras \"oye\", \"hola\", \"buenos días\"). "
          "\"Yo leo un libro\" no lo despierta. Ya no responde a \"Jarvis\".")

    p.add_page()
    titulo("3. Todas las órdenes")
    for nombre, nota, filas in GRUPOS:
        if p.get_y() > p.h - 60:
            p.add_page()
        p.set_font("Segoe", "B", 12.5)
        p.set_text_color(*AZUL)
        p.cell(0, 8, nombre, new_x="LMARGIN", new_y="NEXT")
        p.set_text_color(0, 0, 0)
        tabla([(d, h) for d, h, _, _ in filas])
        if nota:
            texto(nota, 9.5, GRIS)
        p.ln(1)

    titulo("4. Qué pide \"¿Seguro?\"")
    texto("Contesta \"sí\" para seguir. Cualquier otra cosa lo cancela.")
    tabla([
        ("Reiniciar, apagar, suspender o hibernar la PC", "siempre pregunta"),
        ("Cerrar un programa, modo juego o apagar Leo", "pregunta si se lo pides a la IA"),
        ("\"Leo, cierra Discord\" (orden directa)", "no pregunta: lo cierra ya"),
    ], ("Orden", "¿Seguro?"))

    titulo("5. La clave de la IA")
    texto("La IA necesita una clave de Google (gratis). Está en el archivo clave.txt, en la carpeta Jarvis-Leonel.\n"
          "No la compartas ni la pegues en chats. Sin clave, Leo dice \"No tengo clave para la IA\" "
          "y las órdenes de este manual siguen funcionando.\n"
          "Sacar una nueva: entra a aistudio.google.com/apikey, toca \"Create API key\", "
          "cópiala en clave.txt y vuelve a abrir Leo.")

    titulo("6. Problemas comunes")
    tabla([
        ("No me oye", "Acércate. Cierra y abre Leo callado. Si sigue, baja \"sensibilidad\" en config.json."),
        ("Corta mis frases", "Baja \"sensibilidad\" en config.json."),
        ("Google está lleno", "La IA tarda o falla. Leo prueba otro modelo; si no, intenta en un rato."),
        ("Sin internet", "Volumen, programas y RAM sí. Canciones, IA y clima no. Con voz Alex, Leo sigue hablando."),
        ("Abrió algo que no era", "Di la orden más clara, como en este manual."),
    ], ("Si pasa", "Haz esto"))

    p.output(destino)


if __name__ == "__main__":
    fallos, sin_manual = revisar()
    for f in fallos:
        print("FALLA", f)
    if sin_manual:
        print("Órdenes sin fila en el manual:", ", ".join(sorted(sin_manual)))
    if fallos or sin_manual:
        sys.exit(1)
    destino = os.path.join(CARPETA, "Manual-Jarvis.pdf")
    pdf(destino)
    print("OK", destino)
