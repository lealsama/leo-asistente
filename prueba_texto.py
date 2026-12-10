"""Prueba rápida de las órdenes sin micrófono ni navegador (RAMMap simulado)."""
import re

import comandos
import jarvis

j = jarvis.Jarvis(simular=True, voz=False)
orig = comandos._nivel_actual()
print("volumen original", orig)
for f in ["jarvis baja el volumen", "Jarvis, sube el volumen", "jarvis volumen al cincuenta",
          "jarvis pon el volumen al 30", "jarvis silencio", "jarvis quita el silencio",
          "jarvis limpia la RAM", "jarvis ejecuta limpieza de RAM en RAMMap",
          "hola como estas", "jarvis", "jarvis haz un cafe", "adios jarvis", "jarvis apagate"]:
    print(">>", f, "| (seguir, esperar):", j.procesar_frase(f), "| vol:", comandos._nivel_actual())
comandos._poner_volumen(j, orig)
print("volumen restaurado", comandos._nivel_actual())

for f in ["pon despacito de luis fonsi", "reproduce bohemian rhapsody de queen",
          "abre el bloc de notas", "abre youtube music", "abre la calculadora",
          "abre y utopias equipos son flavor rexach", "abre yutub", "abre llu tu music",
          "pon musica", "pon una cancion", "pon el volumen al 20"]:
    orden = j.re_youtube.sub("youtube", f)
    for p, a in comandos.ORDENES:
        m = re.search(p, orden)
        if m:
            print("MATCH", repr(f), "->", a.__name__, "| canción:", comandos.sacar_cancion(orden))
            break

for g in ["Jarvis abre YouTube Music y pon Sunflower de Rex Orange County", "pon música",
          "reproduce la canción Blinding Lights de The Weeknd", "abre YouTube Music",
          "pon Bohemian Rhapsody en YouTube Music"]:
    print("Google ->", repr(g), "->", repr(comandos.sacar_cancion(g)))

from ytmusicapi import YTMusic
r = YTMusic().search("despacito luis fonsi", filter="songs", limit=1)[0]
print("ytmusic:", r["title"], r["videoId"], [a["name"] for a in r["artists"]])
