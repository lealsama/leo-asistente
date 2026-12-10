"""Prueba cuentas y porcentajes por texto (sin voz, sin tocar volumen ni brillo).
Uso: .venv\\Scripts\\python.exe prueba_cuentas.py"""
import re

import comandos
from jarvis import Jarvis, normalizar

j = Jarvis(simular=True, voz=False)
dicho = []
j.decir = lambda t: dicho.append(t)

# (lo que escribe Google, orden esperada, lo que debe decir o None)
CASOS = [
    ("Cuánto es el 37% de 1200 lempiras", "calcular", "El 37 por ciento de 1200 es 444"),
    ("cuánto es el 37% de 1200", "calcular", "El 37 por ciento de 1200 es 444"),
    ("37 por ciento de 1200", "calcular", "El 37 por ciento de 1200 es 444"),
    ("el 37% de 1200", "calcular", "El 37 por ciento de 1200 es 444"),
    ("cuánto es 15 % de 200", "calcular", "El 15 por ciento de 200 es 30"),
    ("treinta y siete por ciento de mil doscientos", "calcular", "El 37 por ciento de 1200 es 444"),
    ("cuánto es el 12.5% de 80", "calcular", "El 12 punto 5 por ciento de 80 es 10"),
    ("1200 más el 15%", "calcular", "1200 más el 15 por ciento es 1380"),
    ("cuánto es 1200 menos el 10%", "calcular", "1200 menos el 10 por ciento es 1080"),
    ("cuánto es 25 por 4", "calcular", "25 por 4 es 100"),
    ("100 entre 8", "calcular", "100 entre 8 es 12 punto 5"),
    # volumen y brillo con % siguen siendo volumen y brillo
    ("sube el volumen 25%", "subir_volumen", None),
    ("volumen al 45%", "volumen_a", None),
    ("baja el brillo 20 por ciento", "bajar_brillo", None),
    ("pon el volumen al 50 por ciento de una vez", "volumen_a", None),
    ("sube el volumen más 20%", "subir_volumen", None),
]

fallos = 0
for texto, quiere, dice in CASOS:
    orden = " ".join(normalizar(texto))
    hit = next(((p, a) for p, a in comandos.ORDENES if re.search(p, orden)), (None, None))
    nombre = hit[1].__name__ if hit[1] else None
    ok = nombre == quiere
    if ok and dice:
        dicho.clear()
        j.texto = texto
        hit[1](j, re.search(hit[0], orden))
        ok = dicho == [dice]
    print(("OK   " if ok else "FALLA"), repr(texto), "->", nombre, dicho if dice else "")
    fallos += not ok
print("\nTodo bien" if not fallos else f"\n{fallos} fallas")
