"""Ayudante de voz Kokoro (local). Corre con .venv_kokoro (Python 3.14: onnxruntime no existe para 3.15).
Carga el modelo una vez y queda esperando. Protocolo por líneas JSON:
  entrada: {"texto": "...", "voz": "em_alex", "velocidad": 1.0, "ruta": "C:/.../x.wav"}
  salida:  "ok" o "error: ..."
Al arrancar escribe "listo" (o "error: ..." si no pudo cargar)."""
import json
import os
import sys

CARPETA = os.path.dirname(os.path.abspath(__file__))
VOCES = os.path.join(CARPETA, "voces_kokoro")


def main():
    try:
        import soundfile as sf
        from kokoro_onnx import Kokoro
        # fp32: en este CPU es ~8 veces más rápido que el int8 (0.8 s contra 6.5 s por frase corta)
        k = Kokoro(os.path.join(VOCES, "kokoro-v1.0.onnx"), os.path.join(VOCES, "voices-v1.0.bin"))
    except Exception as e:
        print(f"error: {type(e).__name__}: {e}", flush=True)
        return
    print("listo", flush=True)
    for linea in sys.stdin:
        try:
            p = json.loads(linea)
            audio, tasa = k.create(p["texto"], voice=p.get("voz", "em_alex"),
                                   speed=float(p.get("velocidad", 1.0)), lang="es")
            sf.write(p["ruta"], audio, tasa)
            print("ok", flush=True)
        except Exception as e:
            print(f"error: {type(e).__name__}: {e}", flush=True)


if __name__ == "__main__":
    main()
