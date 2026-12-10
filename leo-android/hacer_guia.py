"""Genera GUIA-Leo-Android.pdf (en la PC). Uso: ..\\.venv\\Scripts\\python.exe hacer_guia.py"""
import os

from fpdf import FPDF
from fpdf.fonts import FontFace

CARPETA = os.path.dirname(os.path.abspath(__file__))
AZUL, GRIS = (31, 78, 121), (90, 90, 90)

p = FPDF(format="Letter")
p.set_margins(18, 16, 18)
p.set_auto_page_break(True, 16)
p.add_font("Segoe", "", r"C:\Windows\Fonts\segoeui.ttf")
p.add_font("Segoe", "B", r"C:\Windows\Fonts\segoeuib.ttf")
p.add_font("Consola", "", r"C:\Windows\Fonts\consola.ttf")
p.set_title("Leo en tu celular")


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
    p.multi_cell(0, 5.8, t, new_x="LMARGIN", new_y="NEXT")
    p.set_text_color(0, 0, 0)


def codigo(t):
    p.set_font("Consola", "", 10.5)
    p.set_fill_color(238, 244, 250)
    p.multi_cell(0, 6, t, fill=True, new_x="LMARGIN", new_y="NEXT")
    p.ln(1)


def tabla(filas, cabeza):
    p.set_font("Segoe", "", 10.5)
    with p.table(col_widths=(55, 45), line_height=6.2, text_align="LEFT",
                 headings_style=FontFace(emphasis="B", color=(255, 255, 255), fill_color=AZUL),
                 cell_fill_color=(238, 244, 250), cell_fill_mode="ROWS", borders_layout="HORIZONTAL_LINES") as t:
        for fila in [cabeza] + filas:
            r = t.row()
            for c in fila:
                r.cell(c)
    p.ln(2)


p.add_page()
p.set_font("Segoe", "B", 28)
p.set_text_color(*AZUL)
p.cell(0, 14, "Leo en tu celular", new_x="LMARGIN", new_y="NEXT")
texto("Galaxy S22 Ultra. Tocas un botón, hablas, y Leo lo hace.", 13, GRIS)

titulo("Ya está hecho (por cable)")
tabla([("Termux 0.118.3", "instalada"), ("Termux:API 0.53.0", "instalada"), ("Termux:Widget 0.15.0", "instalada"),
       ("Micrófono, mostrar sobre apps, brillo", "permitidos"), ("Batería sin restricción", "activado")],
      ("App o permiso", "Estado"))
texto("Si algún día las instalas de nuevo: bájalas de F-Droid (f-droid.org), no de Play Store. "
      "Las tres deben venir del mismo lugar.", 10, GRIS)

titulo("Lo que falta (unos 10 minutos)")
texto("1. Abre la carpeta leo-android en OneDrive (Documentos > Jarvis-Leonel > leo-android).\n"
      "    Descarga leo.py e instalar.sh. Quedan en la carpeta Descargas del celular.\n"
      "    Muévelos a una carpeta nueva: Descargas/leo-android.\n"
      "2. Clave de la IA: crea en Descargas un archivo clave.txt con tu clave de Gemini (una sola línea).\n"
      "    Es opcional. Sin clave, Leo hace todo menos las preguntas libres.\n"
      "3. Abre Termux. La primera vez tarda un minuto preparando todo (necesita internet).\n"
      "4. Escribe esto y toca Enter. Si pregunta por permiso de archivos, toca Permitir:")
codigo("termux-setup-storage")
texto("5. Escribe esto y toca Enter. Tarda unos minutos. Si pregunta algo, escribe s y Enter:")
codigo("bash /sdcard/Download/leo-android/instalar.sh")
texto("6. Al final dice la hora en voz alta. Eso quiere decir que Leo ya funciona.\n"
      "7. Pon el botón: mantén el dedo en la pantalla de inicio > Widgets > Termux:Widget.\n"
      "    Arrástralo y elige Leo.\n"
      "8. Toca el botón Leo, espera el tono y habla. Ejemplo: \"abre WhatsApp\".")

titulo("Voz de hombre")
texto("Ajustes > Administración general > Configuración de Texto a voz.\n"
      "Motor preferido: Servicios de voz de Google. Toca el engrane > Instalar datos de voz > "
      "Español (Estados Unidos o México) > elige una voz de hombre.\n"
      "Para que te entienda en español: el teclado de voz de Google debe estar en Español (México).")

p.add_page()
titulo("Qué le puedes decir")
tabla([
    ("abre WhatsApp / la cámara / TikTok", "abre la app"),
    ("pon Sunflower de Rex Orange County", "la pone en YouTube Music"),
    ("pon música", "abre YouTube Music"),
    ("sube el volumen / baja el volumen 2 veces", "+10% / -20%"),
    ("volumen al 40", "lo deja en 40%"),
    ("silencio / quita el silencio", "sin sonido / vuelve"),
    ("prende la linterna / apaga la linterna", "linterna"),
    ("brillo al 30 / sube el brillo / brillo automático", "pantalla"),
    ("cuánta batería tengo", "dice el %"),
    ("qué hora es / qué día es hoy", "hora y fecha"),
    ("temporizador de 10 minutos", "lo pone en Reloj"),
    ("alarma a las 6 y media de la mañana", "la pone en Reloj"),
    ("clima en San Sebastián / va a llover", "clima de hoy"),
    ("buenos días", "hora, clima y batería"),
    ("cuánto es el 37% de 1200", "dice 444"),
    ("cualquier otra pregunta", "la IA contesta corto"),
], ("Dices", "Hace"))
texto("No hace llamadas, no manda mensajes y no paga nada.", 10, GRIS)

titulo("Si algo falla")
tabla([
    ("No me oye", "Revisa el permiso de micrófono de Termux:API."),
    ("No habla", "Revisa Texto a voz (arriba) y el volumen."),
    ("No abre la app", "Ajustes > Apps > Termux > Mostrar sobre otras apps: activado."),
    ("No cambia el brillo", "Ajustes > Apps > Termux:API > Cambiar ajustes del sistema: activado."),
    ("Dice: No tengo clave", "Pon clave.txt en Descargas y corre instalar.sh otra vez."),
], ("Si pasa", "Haz esto"))
texto("Tu clave queda guardada solo dentro de Termux. No la compartas.", 10, GRIS)

destino = os.path.join(CARPETA, "GUIA-Leo-Android.pdf")
p.output(destino)
print("OK", destino)
