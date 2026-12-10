# Jarvis-Leonel

Asistente de voz con órdenes fijas. Se llama **Leo** y responde a "Leo" (`"nombre"` y
`palabras_activacion` en `config.json`). La carpeta, la tarea "Jarvis-Leonel" y los íconos siguen con el nombre viejo.
"Leo" solo vale al inicio de la frase (o tras "oye", "hola", "buenos días"): "yo leo un libro" no lo despierta.
Prueba: `.venv\Scripts\python.exe prueba_leo.py`.

- **Vosk** (sin internet, en tu PC) solo escucha la palabra "Jarvis".
- Al oírla suena un **bip**, y lo que dices se manda a **Google** (gratis, sin clave, necesita internet). Google entiende español e inglés.
- Sin internet, la orden la entiende Vosk. Funciona para volumen, RAM y programas; los nombres de canciones no.

## Cómo hablarle

Di todo seguido: **"Jarvis, pon Sunflower de Rex Orange County"**. Jarvis escucha hasta que te callas (0.8 s) o hasta 8 s.
O di solo "Jarvis", espera el bip y di la orden (tienes 5 s para empezar).
Habla normal, a menos de un metro del micrófono.

| Di | Hace |
|---|---|
| Jarvis limpia la RAM / ejecuta limpieza de RAM en RAMMap | RAMMap vacía working sets, standby y prioridad 0 |
| Jarvis sube / baja el volumen | +10% / -10% |
| Jarvis sube el volumen 3 veces | +10% tres veces (= +30%) |
| Jarvis sube el volumen 25% / en 25 | +25% |
| Jarvis baja el volumen dos veces 5% | -5% dos veces |
| Jarvis volumen al 45% / pon el volumen en 45 | lo deja en 45% exacto |
| Jarvis sube el volumen al máximo | 100% |
| Jarvis silencio / quita el silencio | mute / unmute |
| Jarvis pon Sunflower de Rex Orange County | busca la canción y la abre en YouTube Music |
| Jarvis abre YouTube Music y pon Sunflower | igual |
| Jarvis pon música / pon una canción | pregunta "¿Qué canción?", bip, y te escucha |
| Jarvis abre YouTube Music | abre music.youtube.com |
| Jarvis abre la calculadora | abre un programa de `config.json` |
| Jarvis apágate / adiós Jarvis | cierra Jarvis |

## Música

1. Google escribe la frase: "pon Sunflower de Rex Orange County".
2. Jarvis busca la canción en YouTube Music y la abre.
3. Si no dijiste canción ("pon música"), pregunta **"¿Qué canción?"**. Di solo el nombre después del bip.
4. Sin internet: dice "No te entendí la canción" y no abre nada.

Si sin internet Vosk oye mal "YouTube" ("y utopías", "yutub"...), agrega lo que oye a `variantes_youtube` en `config.json`.

## Elegir el micrófono

```
.venv\Scripts\python.exe jarvis.py --listar-microfonos
```

Sale una lista con números. En `config.json` pon `"microfono": 10` (el número) o `"microfono": "Realtek"` (parte del nombre).
`null` = el micrófono de Windows.

Al arrancar, Jarvis mide 1.5 s el ruido del cuarto. **Quédate callado** cuando inicia.
Ajustes en `"escucha"` de `config.json`:

| Campo | Qué hace |
|---|---|
| `sensibilidad` | más alto = hay que hablar más fuerte (2.5) |
| `umbral_minimo` | nivel mínimo para contar como voz (150) |
| `silencio_fin_seg` | silencio que cierra la orden (0.8) |
| `max_orden_seg` | largo máximo de una orden (8) |
| `espera_voz_seg` | cuánto espera tras "Jarvis" solo (5) |

La consola y `jarvis.log` muestran `Micrófono: ... | ruido N | umbral de voz N`, `Vosk oyó`, `Google oyó` y `Entendido por`.
Si corta tus frases, baja `sensibilidad`. Si se queda grabando con ruido, súbela.

## Arrancar

- En segundo plano (sin ventana ni pestaña): icono **Jarvis** en el Escritorio o en el menú Inicio.
- Cerrarlo: di "Jarvis, apágate" o usa el icono **Detener Jarvis**.
- Con ventana, para ver lo que oye: `iniciar-jarvis.bat`.
- Solo se abre una copia a la vez.
- Al prender la PC, como administrador: abre PowerShell **como administrador** en esta carpeta y corre:
  `powershell -ExecutionPolicy Bypass -File .\instalar-inicio.ps1`
- Quitarlo: igual, con `quitar-inicio.ps1`.

## Más órdenes

| Di | Hace |
|---|---|
| Jarvis, pausa / sigue | pausa o sigue lo que suena |
| Jarvis, siguiente / otra canción / anterior | cambia de canción |
| Jarvis, ¿qué suena? | dice canción y artista |
| Jarvis, salida audífonos / salida bocinas / cambia la salida de audio | cambia por dónde suena |
| Jarvis, cierra Discord / finaliza la tarea de Brave | finalizar tarea (forzado, no guarda) |
| Jarvis, minimiza todo / muestra el escritorio | minimiza las ventanas |
| Jarvis, captura de pantalla | la guarda en Imágenes\Capturas de pantalla |
| Jarvis, bloquea la PC | bloquea |
| Jarvis, reinicia la PC | pregunta "¿Seguro?"; di "sí" |
| Jarvis, sube el brillo / baja el brillo 2 veces / brillo al 40% | igual que el volumen |
| Jarvis, cuánto es 25 por 4 / 100 entre 8 / 3 más 2 | dice el resultado |
| Jarvis, temporizador de 10 minutos | avisa con bips y voz |
| Jarvis, recuérdame a las 5 estudiar / en 20 minutos sacar la ropa | avisa a esa hora |
| Jarvis, recuérdame mañana a las 8 de la mañana ir al banco | avisa mañana |
| Jarvis, mis recordatorios | los lee |
| Jarvis, mutea Discord | silencia o activa tu micrófono en Discord |
| Jarvis, empieza a grabar / deja de grabar | OBS (si está cerrado, lo abre grabando) |
| Jarvis, buenos días | hora, día, clima y recordatorios de hoy (pregunta: ¿Comayagua o San Sebastián?) |
| Jarvis, ¿cómo está el clima en San Sebastián? / ¿va a llover? | el clima de hoy |
| Jarvis, apaga la PC / suspende la PC / hiberna la PC | pregunta "¿Seguro?"; di "sí" |
| Jarvis, modo silencioso / modo ahorro | modo de energía "máxima eficiencia" |
| Jarvis, modo equilibrado / modo normal | modo de energía "equilibrado" |
| Jarvis, modo rendimiento / modo turbo / ventiladores al máximo | modo de energía "máximo rendimiento" |

Los modos son los de Windows (Configuración > Energía). No mueven los ventiladores directo:
cambian cuánta fuerza usa la laptop, y con eso cuánto calienta y cuánto suenan.
Para el modo real de los ventiladores di "Jarvis, abre Omen" o "abre el control de ventiladores":
abre OMEN Gaming Hub y ahí lo cambias.

El clima es de Open-Meteo (gratis, sin clave). Las ciudades están en `"ciudades"` de `config.json`;
si no contestas cuál, usa `"ciudad_por_defecto"`. Sin internet se salta el clima.

Los recordatorios se guardan en `recordatorios.json`. Si Jarvis estaba apagado, los avisa al abrir.
Los temporizadores se pierden si cierras Jarvis.

**Atajos que debes poner una vez** (están en `"atajos"` de `config.json`):

- Discord → Ajustes → Atajos de teclado → "Activar/desactivar silencio" = `Ctrl+Shift+F9`.
- OBS → Ajustes → Atajos → "Iniciar grabación" = `Ctrl+Shift+F11` y "Detener grabación" = `Ctrl+Shift+F12`.

## Voz

- Por defecto: Alex = Kokoro `em_alex`, local y sin internet (`motor_voz`, `voz_kokoro`, `velocidad_kokoro`).
  Corre en `kokoro_voz.py` con `.venv_kokoro` (Python 3.14; onnxruntime no existe para 3.15), modelo fp32 en
  `voces_kokoro\`. Se carga una vez al arrancar (~430 MB de RAM, ~1 s por frase corta).
- Si Kokoro falla, usa edge-tts Álvaro (`es-ES-AlvaroNeural`, -8%, -5Hz) y lo anota en `jarvis.log`.
- "Leo, cambia de voz" rota Alex → Álvaro → normal (`es-MX-JorgeNeural`). "Leo, pon la voz de Alex / de Álvaro",
  "Leo, usa la voz normal" eligen una. Se guarda en `config.json`.
- Prueba: `.venv\Scripts\python.exe prueba_kokoro.py` (tiempo, RAM y respaldo, sin sonido).
- Muestras: `muestra_a_jorge.mp3`, `muestra_b_alvaro.mp3`, `muestra_c_alvaro_grave.mp3` (hechas con `muestras_voz.py`).

## IA (cerebro en la nube)

Si ninguna orden fija encaja, la frase va a la IA (Gemini, gratis).
Ejemplos: "Jarvis, ¿qué es un agujero negro?", "Jarvis, me arde la vista" (baja el brillo).

- Solo usa las órdenes de esta lista. No corre comandos libres.
- Antes de cerrar programas, apagarse, reiniciar o el modo juego, pregunta "¿Seguro?".
- Recuerda las últimas 10 charlas y tus gustos en `memoria.json`.
  Bórrala diciendo "Jarvis, borra tu memoria" o borrando el archivo.
- La clave va en `clave.txt` (una línea) o en la variable `GEMINI_API_KEY`. Nunca la compartas.
- Sin clave dice "No tengo clave para la IA". Las órdenes fijas siguen igual.
- Si el modelo de Google está lleno, usa solo el de respaldo (`gemini_respaldo`).
- Cambiar a Claude: en `config.json`, `"proveedor": "claude"`, y la clave en `ANTHROPIC_API_KEY` o `clave.txt`. Claude es de pago.
- Probar sin internet: `.venv\Scripts\python.exe prueba_cerebro.py`

## Modo juego

| Di | Hace |
|---|---|
| Jarvis, modo juego | pregunta "¿Qué juego quieres abrir?"; contesta "Outlast" o "Valorant" |
| Jarvis, modo juego Outlast | va directo |
| Jarvis, activa el modo juego y abre Valorant | va directo |

Pasos: cierra los programas de la lista, limpia la RAM con RAMMap y abre el juego.

- Juegos de Steam y Epic: los encuentra solo.
- Otros: agrégalos en `"juegos"` de `config.json`, con el nombre de su acceso directo (`"nikke": "NIKKE"`).
- Programas que cierra: `"modo_juego": {"cerrar": ["Discord.exe", "Code.exe"]}`. Viene vacío. Los cierra de forma normal, así que pueden pedirte guardar.
- `"limpiar_ram": false` lo desactiva. Sin admin, Windows pide permiso.

## Carpetas y búsqueda de archivos

| Di | Hace |
|---|---|
| Jarvis, abre el explorador de archivos / abre archivos / abre carpetas | abre el Explorador |
| Jarvis, abre la carpeta de descargas / abre descargas | abre Descargas |
| Jarvis, abre el explorador de archivos en imágenes | abre Imágenes |
| Jarvis, abre mis documentos / abre carpeta videos / abre el disco C | abre esa carpeta |
| Jarvis, busca tarea | busca "tarea" en tu carpeta de usuario |
| Jarvis, busca el archivo informe en descargas | busca "informe" en Descargas |
| Jarvis, busca rammap en el disco C | busca en todo el disco (más lento) |

Carpetas que conoce: descargas, documentos, escritorio, imágenes/fotos, videos, música, OneDrive, disco C.
Agrega más en `config.json`, en `"lugares_busqueda"`: `"proyectos": "C:\\ruta\\a\\proyectos"`.

## Programas

Jarvis abre solo cualquier programa que tenga **acceso directo** en la barra de tareas, el menú Inicio o el Escritorio.
Ejemplos: "Jarvis, abre Discord", "abre Steam", "abre Valorant", "abre Visual Studio Code".
Tolera nombres incompletos ("abre visual") o mal dichos ("discor").

YouTube Music abre tu **app de la barra de tareas** (Brave), y las canciones se ponen dentro de esa app.

Para un apodo, en `config.json` dentro de `"programas"` agrega `"lo que dices": "nombre del acceso directo"`.
Ejemplo: `"juego": "VALORANT"`. También acepta una ruta: `"notas": "notepad.exe"`.
Si instalas un programa nuevo, reinicia Jarvis para que lo vea.

## Agregar una orden nueva

En `comandos.py`:
1. Escribe una función `def mi_orden(j, m):` y usa `j.decir("...")` para responder.
2. Agrega una línea a la lista `ORDENES`: `(r"patrón", mi_orden)`.

El texto llega en minúsculas y sin tildes.

## Probar sin micrófono

```
.venv\Scripts\python.exe jarvis.py --texto "jarvis baja el volumen"
.venv\Scripts\python.exe jarvis.py --texto "jarvis limpia la ram" --simular
.venv\Scripts\python.exe jarvis.py --probar-modelo
.venv\Scripts\python.exe prueba_texto.py    (órdenes escritas)
.venv\Scripts\python.exe prueba_audio.py    (voz de Windows -> Vosk -> Google -> orden)
```

## Cambiar la voz

Jarvis habla con voces neurales de Microsoft (edge-tts, gratis, necesita internet).
Cambia `"voz"` en `config.json`. Opciones:

- `es-MX-JorgeNeural` (hombre, México; la de fábrica)
- `es-MX-DaliaNeural` (mujer, México)
- `es-ES-AlvaroNeural` (hombre, España)
- `es-US-AlonsoNeural` (hombre, EE. UU.)

Sin internet, usa sola la voz de Windows (pyttsx3) por 5 minutos y luego reintenta.

## Si no te entiende "Jarvis"

El modelo pequeño no conoce la palabra "Jarvis" y la oye como "harris", "y hardy", etc.
Mira en `jarvis.log` las líneas `Vosk oyó:` y agrega lo que oye a `palabras_activacion` en `config.json`.

## Archivos

- `jarvis.py`: el motor (micrófono, palabra Jarvis, voz).
- `comandos.py`: la tabla de órdenes.
- `cerebro.py`: la IA y sus herramientas.
- `clave.txt`: tu clave de la IA (privada). `memoria.json`: lo que recuerda.
- `config.json`: programas, palabras de activación, RAMMap.
- `tools\RAMMap64.exe`: copia de RAMMap (Sysinternals).
- `models\`: modelo de voz Vosk.
- `jarvis.log`: registro.
