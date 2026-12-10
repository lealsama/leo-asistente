"""Hace 3 muestras de voz en mp3 (edge-tts, voces de Microsoft; sin clonar a nadie).
Uso: .venv\\Scripts\\python.exe muestras_voz.py"""
import asyncio

import edge_tts

FRASE = "Buenas noches, señor. Todos los sistemas están en línea."
MUESTRAS = [("muestra_a_jorge.mp3", "es-MX-JorgeNeural", "-8%", "-6Hz"),
            ("muestra_b_alvaro.mp3", "es-ES-AlvaroNeural", "-8%", "-5Hz"),
            ("muestra_c_alvaro_grave.mp3", "es-ES-AlvaroNeural", "-12%", "-10Hz")]


async def main():
    for nombre, voz, rate, pitch in MUESTRAS:
        await edge_tts.Communicate(FRASE, voz, rate=rate, pitch=pitch).save(nombre)
        print(nombre, "ok")

asyncio.run(main())
