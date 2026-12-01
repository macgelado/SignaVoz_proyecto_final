# Programa principal de SignaVoz.
# Lee la cámara, corrige la distorsión, pone la imagen en espejo y la divide en dos
# mitades (persona A y persona B).
#   1. Cada mitad empieza BLOQUEADA: la persona tiene que enseñar sus 4 tarjetas en
#      orden dentro del recuadro para desbloquearla (patrones.py + seguridad.py).
#   2. Desbloqueada, se detectan y siguen sus dos manos (guantes de color, manos.py),
#      se cuentan los dedos de cada una (dedos.py) y el gesto se convierte en una letra
#      u orden (alfabeto.py) que va al chat compartido de abajo (chat.py), que lo lee en
#      voz alta al enviar (voz.py).
# Teclas: 'r' vuelve a bloquear todo, 'i' cambia el idioma de la voz,
#         'm' muestra/oculta la máscara de los guantes, 'f' pantalla completa sí/no, 'q' sale.

import os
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

VERDE, GRIS, ROJO, BLANCO = (0, 220, 0), (200, 200, 200), (0, 0, 255), (255, 255, 255)
COLOR_PERSONA = chat.COLOR_PERSONA          # los mismos colores que el chat (A rosa, B morado)
LADO_ICONO = 50
FUENTE = cv2.FONT_HERSHEY_SIMPLEX

# Calibración hecha offline
datos = np.load(config.ARCHIVO_CALIBRACION)
K, dist = datos["K"], datos["dist"]

# Iconos de las tarjetas para dibujar la secuencia que se lleva
iconos = {f: cv2.resize(cv2.imread(os.path.join(config.CARPETA_TARJETAS, f"{f}.png")), (LADO_ICONO, LADO_ICONO))
          for f in config.FIGURAS}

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
            "manos": [manos.nueva_mano(), manos.nueva_mano()],
            "gestos": alfabeto.nuevo_estado(),
            "dedos": (None, None)}


personas = [nueva_persona(config.CONTRASENA_A), nueva_persona(config.CONTRASENA_B)]
mi_chat = chat.nuevo_chat()


def texto_cv(texto: str) -> str:
    """cv2.putText no sabe escribir la Ñ: la cambiamos por N~ en los dibujos de OpenCV."""
    return texto.replace("Ñ", "N~")


def dibujar_seguridad(vista, x0, estado, figura, t):
    """Dibuja en la mitad que empieza en x0 el estado del sistema de seguridad."""
    x, y, lado = patrones.zona_tarjeta(vista[:alto_util, x0:x0 + mitad])
    x += x0
    if seguridad.mostrando_incorrecto(estado, t):
        cv2.putText(vista, "INCORRECTO", (x - 20, y - 50), FUENTE, 1.3, ROJO, 3)
    else:
        cv2.putText(vista, "BLOQUEADO", (x, y - 50), FUENTE, 1.3, BLANCO, 3)
    color = VERDE if figura else GRIS
    cv2.rectangle(vista, (x, y), (x + lado, y + lado), color, 3)
    cv2.putText(vista, figura or "ensena tu tarjeta", (x, y - 12), FUENTE, 0.8, color, 2)

    # 4 casillas debajo del recuadro con las tarjetas ya metidas
    hueco = 10
    x_casilla = x + (lado - 4 * LADO_ICONO - 3 * hueco) // 2
    y_casilla = y + lado + 15
    for i in range(len(estado["contrasena"])):
        xi = x_casilla + i * (LADO_ICONO + hueco)
        if i < len(estado["secuencia"]):
            vista[y_casilla:y_casilla + LADO_ICONO, xi:xi + LADO_ICONO] = iconos[estado["secuencia"][i]]
        cv2.rectangle(vista, (xi, y_casilla), (xi + LADO_ICONO, y_casilla + LADO_ICONO), BLANCO, 2)


def dibujar_manos(vista, x0, persona, p):
    """Recuadro de cada mano con sus dedos, la letra que se está formando y la chuleta."""
    color = COLOR_PERSONA[persona]
    izq, der = manos.izquierda_y_derecha(p["manos"])
    for mano, n in zip((izq, der), p["dedos"]):
        if mano is not None:
            x, y, w, h = mano["ventana"]
            cv2.rectangle(vista, (x, y), (x + w, y + h), color, 3)
            cv2.putText(vista, "?" if n is None else str(n), (x, max(y - 10, 30)), FUENTE, 1.4, color, 3)
    for m in p["manos"]:                            # manos sueltas (todavía sin pareja)
        if m["activa"] and m is not izq and m is not der:
            x, y, w, h = m["ventana"]
            cv2.rectangle(vista, (x, y), (x + w, y + h), GRIS, 2)

    # Letra u orden que se está formando, con una barra que se llena
    candidato = p["gestos"]["candidato"]
    if candidato is not None:
        tipo, valor = alfabeto.gesto_a_accion(*candidato)
        texto = texto_cv(valor if tipo == "letra" else valor.upper())
        cv2.putText(vista, texto, (x0 + mitad // 2 - 40, 110), FUENTE, 2.2 if tipo == "letra" else 1.1, BLANCO, 4)
        largo = int(200 * alfabeto.progreso(p["gestos"]))
        cv2.rectangle(vista, (x0 + mitad // 2 - 100, 125), (x0 + mitad // 2 + 100, 137), GRIS, 2)
        cv2.rectangle(vista, (x0 + mitad // 2 - 100, 125), (x0 + mitad // 2 - 100 + largo, 137), color, -1)
    elif p["gestos"]["esperando_reposo"]:
        cv2.putText(vista, "cierra las manos", (x0 + mitad // 2 - 110, 110), FUENTE, 0.8, GRIS, 2)

    # Chuleta del alfabeto arriba a la derecha de la mitad (se resalta la fila de la mano izquierda)
    xc, yc = x0 + mitad - 175, 70
    fila = p["dedos"][0]
    cv2.rectangle(vista, (xc - 10, yc - 22), (xc + 165, yc + 6 * 20 + 26), (40, 40, 40), -1)
    cv2.putText(vista, "izq\\der 1 2 3 4 5", (xc, yc - 5), FUENTE, 0.45, GRIS, 1)
    for f, letras in enumerate(config.TABLA_LETRAS):
        c = color if f == fila else BLANCO
        cv2.putText(vista, f"  {f}     " + " ".join(texto_cv(l) for l in letras), (xc, yc + 18 + 20 * f),
                    FUENTE, 0.5, c, 1)
    cv2.putText(vista, "der 0: 1 esp 2 borr 3 env", (xc, yc + 18 + 20 * 6), FUENTE, 0.4, GRIS, 1)


fps = 0
t_anterior = time.time()
ver_mascara = False

# Ventana a pantalla completa (la imagen se escala a la pantalla sin deformarse)
cv2.namedWindow("SignaVoz", cv2.WINDOW_NORMAL)
cv2.setWindowProperty("SignaVoz", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
pantalla_completa = True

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
            figura, _ = patrones.detectar_figura(frame[y:y + lado, x0 + x:x0 + x + lado])
            seguridad.actualizar(p["seguridad"], figura, t)
            dibujar_seguridad(vista, x0, p["seguridad"], figura, t)
            continue

        # 2. Manos: detección y seguimiento
        manos.actualizar_manos(p["manos"], hsv, mascara, x0, x0 + mitad)
        izq, der = manos.izquierda_y_derecha(p["manos"])

        # 3. Dedos de cada mano
        p["dedos"] = tuple(None if mano is None else dedos.contar_dedos(mano["recorte"])[0]
                           for mano in (izq, der))

        # 4. Del gesto a la letra, y al chat
        accion = alfabeto.actualizar(p["gestos"], *p["dedos"])
        if accion is not None and alfabeto.aplicar(accion, mi_chat, i):
            personas[i] = nueva_persona(p["seguridad"]["contrasena"])   # 5 + 0: bloquear
            continue
        dibujar_manos(vista, x0, i, p)

    # Chat compartido (abajo)
    chat.dibujar(vista, mi_chat, t)

    # FPS suavizados para que el número no baile
    fps = 0.9 * fps + 0.1 * (1 / max(t - t_anterior, 1e-6))
    t_anterior = t

    cv2.line(vista, (mitad, 0), (mitad, alto_util), BLANCO, 2)
    cv2.putText(vista, f"Persona A", (20, 40), FUENTE, 1, COLOR_PERSONA[0], 2)
    cv2.putText(vista, f"Persona B", (mitad + 20, 40), FUENTE, 1, COLOR_PERSONA[1], 2)
    cv2.putText(vista, f"FPS: {fps:.1f}", (mitad - 170, 40), FUENTE, 0.8, (0, 255, 255), 2)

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
    elif tecla == ord('f'):
        pantalla_completa = not pantalla_completa
        cv2.setWindowProperty("SignaVoz", cv2.WND_PROP_FULLSCREEN,
                              cv2.WINDOW_FULLSCREEN if pantalla_completa else cv2.WINDOW_NORMAL)
    elif tecla == ord('q'):
        break

chat.cerrar(mi_chat)
cap.release()
cv2.destroyAllWindows()
