# Programa principal de SignaVoz.
# Lee la cámara, corrige la distorsión, pone la imagen en espejo y la divide en dos
# mitades (persona A y persona B).
#   1. Cada mitad empieza BLOQUEADA: la persona tiene que enseñar sus 4 tarjetas en
#      orden dentro del recuadro para desbloquearla (patrones.py + seguridad.py).
#   2. Desbloqueada, se detectan y siguen sus dos manos (guantes, manos.py), se cuentan
#      los dedos de cada una (dedos.py) y el gesto se convierte en una letra u orden
#      (alfabeto.py) que va al chat compartido de abajo (chat.py), que lo lee en voz alta
#      al enviar (voz.py).
# Lo que se dibuja encima del vídeo está en interfaz.py (y el chat en chat.py).
# Teclas: 'r' vuelve a bloquear todo, 'i' cambia el idioma de la voz,
#         'm' muestra/oculta la máscara de los guantes, 'q' sale.

import time
import cv2
import numpy as np
import config
import patrones
import seguridad
import manos
import dedos
import alfabeto
import chat
import interfaz

# Calibración hecha offline
datos = np.load(config.ARCHIVO_CALIBRACION)
K, dist = datos["K"], datos["dist"]

cap = cv2.VideoCapture(config.CAMARA, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.ANCHO)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.ALTO)
ok, frame = cap.read()
if not ok:
    raise SystemExit("No se puede abrir la cámara (prueba a cambiar CAMARA en config.py)")
alto, ancho = frame.shape[:2]
mitad = ancho // 2
alto_util = alto - config.ALTO_CHAT          # la parte de abajo es para el chat

# Los mapas de corrección se calculan una sola vez (así va más rápido que undistort en cada frame)
mapa_x, mapa_y = cv2.initUndistortRectifyMap(K, dist, None, K, (ancho, alto), cv2.CV_16SC2)
valida = manos.zona_valida(mapa_x, mapa_y, ancho, alto)       # sin las franjas negras de remap


def nueva_persona(contrasena: list) -> dict:
    """Todo lo que hay que recordar de una persona entre frames."""
    return {"seguridad": seguridad.nuevo_estado(contrasena),
            "todas_las_manos": [manos.nueva_mano(), manos.nueva_mano()],
            "gestos": alfabeto.nuevo_estado(),
            "figura": None,                  # tarjeta que se ve ahora (mientras está bloqueada)
            "manos": (None, None),           # (mano izquierda, mano derecha) en este frame
            "dedos": (None, None)}           # dedos de cada una


personas = [nueva_persona(config.CONTRASENA_A), nueva_persona(config.CONTRASENA_B)]
mi_chat = chat.nuevo_chat()

fps = 0
t_anterior = time.time()
ver_mascara = False

while True:
    ok, frame = cap.read()
    if not ok:
        print("La cámara no da imagen")
        break

    frame = cv2.remap(frame, mapa_x, mapa_y, cv2.INTER_LINEAR)  # quitar distorsión
    frame = cv2.flip(frame, 1)                                   # vista espejo
    vista = frame.copy()                                         # aquí se dibuja; frame queda limpio
    t = time.time()

    # Máscara de los guantes (una vez por frame, si alguien está desbloqueado)
    if any(p["seguridad"]["desbloqueado"] for p in personas):
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mascara = manos.segmentar_guantes(hsv, valida)

    for i, x0 in enumerate([0, mitad]):
        p = personas[i]
        if not p["seguridad"]["desbloqueado"]:
            # 1. Sistema de seguridad
            x, y, lado = patrones.zona_tarjeta(frame[:alto_util, x0:x0 + mitad])
            p["figura"], _ = patrones.detectar_figura(frame[y:y + lado, x0 + x:x0 + x + lado])
            seguridad.actualizar(p["seguridad"], p["figura"], t)
            continue

        # 2. Manos: detección y seguimiento
        manos.actualizar_manos(p["todas_las_manos"], hsv, mascara, x0, x0 + mitad)
        p["manos"] = manos.izquierda_y_derecha(p["todas_las_manos"])

        # 3. Dedos de cada mano
        p["dedos"] = tuple(None if mano is None else dedos.contar_dedos(mano["recorte"])[0]
                           for mano in p["manos"])

        # 4. Del gesto a la letra, y al chat
        accion = alfabeto.actualizar(p["gestos"], *p["dedos"])
        if accion is not None and alfabeto.aplicar(accion, mi_chat, i):
            personas[i] = nueva_persona(p["seguridad"]["contrasena"])   # 5 + 0: bloquear

    # FPS suavizados para que el número no baile
    fps = 0.9 * fps + 0.1 * (1 / max(t - t_anterior, 1e-6))
    t_anterior = t

    # Dibujo: interfaz arriba y chat compartido abajo
    interfaz.dibujar(vista, personas, fps, t)
    chat.dibujar(vista, mi_chat, t)

    cv2.imshow("SignaVoz", vista)
    if ver_mascara and any(p["seguridad"]["desbloqueado"] for p in personas):
        cv2.imshow("mascara guantes", cv2.resize(mascara, (ancho // 2, alto // 2)))

    tecla = cv2.waitKey(1) & 0xFF
    if tecla == ord('r'):
        personas = [nueva_persona(p["seguridad"]["contrasena"]) for p in personas]
    elif tecla == ord('i'):
        chat.cambiar_idioma(mi_chat)
    elif tecla == ord('m'):
        ver_mascara = not ver_mascara
        if not ver_mascara:
            cv2.destroyWindow("mascara guantes")
    elif tecla == ord('q'):
        break

chat.cerrar(mi_chat)
cap.release()
cv2.destroyAllWindows()
