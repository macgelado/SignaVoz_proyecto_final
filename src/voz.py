# Lectura en voz alta de los mensajes del chat (pyttsx3), con traducción opcional.
#
# Hablar tarda unos segundos, y si se hiciera en el bucle principal el vídeo se
# congelaría. Por eso todo se hace en un hilo aparte: el programa principal mete los
# mensajes en una cola con leer() y sigue; el hilo los va sacando de uno en uno,
# los traduce si hace falta y los lee. El audio se prepara una sola vez al empezar,
# para que cada mensaje se oiga en cuanto se envía.
#
# Hay dos formas de hablar:
#   - Voces de Microsoft Edge (edge-tts): suenan casi como una persona, hay una de
#     hombre y una de mujer en cada idioma, pero necesitan internet. Se usan primero.
#   - pyttsx3: las voces instaladas en Windows. Funcionan sin internet pero suenan
#     más robóticas y solo hay las que tengas instaladas. Se usan si falla lo anterior.
# Cada persona tiene una voz distinta (A y B) y además habla a una velocidad (VELOCIDAD_VOZ).
#
# Para ver las voces que hay en el ordenador y oír las dos personas: python src/voz.py

import asyncio
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time
import config
import traduccion

# Voces de edge-tts para [persona A, persona B] en cada idioma
VOCES_EDGE = {
    "es": ["es-ES-ElviraNeural", "es-ES-AlvaroNeural"],
    "en": ["en-US-JennyNeural", "en-US-GuyNeural"],
    "fr": ["fr-FR-DeniseNeural", "fr-FR-HenriNeural"],
    "it": ["it-IT-ElsaNeural", "it-IT-DiegoNeural"],
    "de": ["de-DE-KatjaNeural", "de-DE-ConradNeural"],
}


def _idioma_de_voz(voz, palabras: list, codigo: str) -> bool:
    """True si la voz de pyttsx3 es del idioma (por su nombre o por su lista de idiomas)."""
    nombre = voz.name.lower()
    if any(p in nombre for p in palabras):
        return True
    for idioma in voz.languages or []:
        if isinstance(idioma, bytes):
            idioma = idioma.decode(errors="ignore")
        if str(idioma).lower().strip("\x05").startswith(codigo):
            return True
    return False


def elegir_voz(voces: list, idioma: str, persona: int):
    """Devuelve el id de la voz para esa persona e idioma (o None si no hay ninguna)."""
    palabras = config.IDIOMAS[idioma][1]
    del_idioma = [v for v in voces if _idioma_de_voz(v, palabras, idioma)]
    if not del_idioma:
        return None
    return del_idioma[persona % len(del_idioma)].id   # A la primera, B la segunda (si hay)


def preparar_edge():
    """Carga edge-tts y el reproductor de audio (pygame) UNA sola vez.
    Arrancar el audio de pygame tarda unos segundos: si se hiciera en cada frase,
    cada mensaje tardaría en oírse mucho más."""
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"   # que pygame no escriba su saludo
    import edge_tts
    import pygame
    if not pygame.mixer.get_init():
        pygame.mixer.init()
    return edge_tts, pygame


def decir_edge(texto: str, idioma: str, persona: int):
    """Lee el texto con una voz de Microsoft Edge (necesita internet, edge-tts y pygame)."""
    edge_tts, pygame = preparar_edge()
    voz = VOCES_EDGE[idioma][persona]
    velocidad = f"{round((config.VELOCIDAD_VOZ[persona] / 170 - 1) * 100):+d}%"   # 170 = normal
    ruta = os.path.join(tempfile.gettempdir(), f"signavoz_{persona}.mp3")
    asyncio.run(edge_tts.Communicate(texto, voz, rate=velocidad).save(ruta))
    pygame.mixer.music.load(ruta)
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        time.sleep(0.05)
    pygame.mixer.music.unload()          # suelta el archivo para poder sobrescribirlo en la siguiente


def decir_pyttsx3(texto: str, idioma: str, persona: int):
    """Lee el texto con las voces instaladas en Windows (sin internet)."""
    import pyttsx3
    motor = pyttsx3.init()
    voz = elegir_voz(motor.getProperty("voices"), idioma, persona)
    if voz is None:
        print(f"[voz] No hay ninguna voz instalada en '{idioma}'. Se usa la de por defecto.")
    else:
        motor.setProperty("voice", voz)
    motor.setProperty("rate", config.VELOCIDAD_VOZ[persona])
    motor.say(texto)
    motor.runAndWait()


def decir(texto: str, idioma: str, persona: int):
    """Lee el texto en voz alta con la voz de esa persona e idioma (espera a que acabe).
    Prueba primero con las voces de Edge y, si no se puede, con pyttsx3."""
    try:
        decir_edge(texto, idioma, persona)
        return
    except Exception as error:
        print(f"[voz] Voz de Edge no disponible ({type(error).__name__}: {error}). Se usa pyttsx3.")
    decir_pyttsx3(texto, idioma, persona)


def _hilo_voz(cola: queue.Queue):
    """Hilo que lee los mensajes de la cola. Termina cuando recibe None.
    Las voces de Edge se reproducen aquí mismo (el audio se prepara una vez al empezar).
    pyttsx3 en Windows no funciona bien dentro de un hilo, así que si hay que usarlo
    (sin internet) la frase se dice en un programa aparte (python src/voz.py --decir ...)."""
    try:
        preparar_edge()                  # se carga ya, mientras el programa arranca
    except Exception as error:
        print(f"[voz] Voces de Edge no disponibles ({type(error).__name__}). Se usará pyttsx3.")
    while True:
        mensaje = cola.get()
        if mensaje is None:
            break
        try:
            # 1) Traducir (si el idioma de salida no es el de escritura)
            if mensaje["idioma"] != config.IDIOMA_ESCRITURA:
                mensaje["traduccion"] = traduccion.traducir(mensaje["texto"], config.IDIOMA_ESCRITURA,
                                                            mensaje["idioma"])
            else:
                mensaje["traduccion"] = mensaje["texto"]

            # 2) Leer en voz alta: con Edge aquí mismo; si no se puede, pyttsx3 en un proceso aparte
            mensaje["estado"] = "hablando"
            texto = mensaje["traduccion"].lower()
            try:
                decir_edge(texto, mensaje["idioma"], mensaje["persona"])
            except Exception as error:
                print(f"[voz] Voz de Edge no disponible ({type(error).__name__}). Se usa pyttsx3.")
                subprocess.run([sys.executable, os.path.abspath(__file__), "--pyttsx3", mensaje["idioma"],
                                str(mensaje["persona"]), texto])
        except Exception as error:
            print(f"[voz] Error: {error}")
        mensaje["estado"] = "leido"


def iniciar() -> queue.Queue:
    """Arranca el hilo de la voz. Devuelve la cola donde se meten los mensajes."""
    cola = queue.Queue()
    threading.Thread(target=_hilo_voz, args=(cola,), daemon=True).start()
    return cola


def leer(cola: queue.Queue, mensaje: dict):
    """Pide que se lea (y traduzca) un mensaje del chat. No espera: vuelve enseguida."""
    mensaje["estado"] = "en cola"
    cola.put(mensaje)


def parar(cola: queue.Queue):
    """Termina el hilo de la voz (después de leer lo que quede en la cola)."""
    cola.put(None)


if __name__ == "__main__":
    # Lo usa el hilo de la voz: python src/voz.py --decir <idioma> <persona> <texto>
    if len(sys.argv) >= 5 and sys.argv[1] == "--decir":
        decir(" ".join(sys.argv[4:]), sys.argv[2], int(sys.argv[3]))
        sys.exit()
    if len(sys.argv) >= 5 and sys.argv[1] == "--pyttsx3":
        decir_pyttsx3(" ".join(sys.argv[4:]), sys.argv[2], int(sys.argv[3]))
        sys.exit()

    # Prueba: python src/voz.py -> lista las voces y dice una frase con la de cada persona
    import pyttsx3
    voces = pyttsx3.init().getProperty("voices")
    print("Voces instaladas:")
    for v in voces:
        print(f"  - {v.name}   ({v.id})")
    print()
    for idioma in config.IDIOMAS:
        ids = [elegir_voz(voces, idioma, p) for p in (0, 1)]
        nombres = [next((v.name for v in voces if v.id == i), "ninguna") for i in ids]
        print(f"{idioma}: persona A -> {nombres[0]} | persona B -> {nombres[1]}")
    print("\nCon voces de Edge (si hay internet):")
    for idioma in config.IDIOMAS:
        print(f"{idioma}: persona A -> {VOCES_EDGE[idioma][0]} | persona B -> {VOCES_EDGE[idioma][1]}")
    decir("hola, soy la persona a", "es", 0)
    decir("hola, soy la persona b", "es", 1)
    decir("hello, I am person a", "en", 0)