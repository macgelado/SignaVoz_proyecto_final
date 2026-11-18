# Programa principal de SignaVoz.
# Lee la cámara, corrige la distorsión, pone la imagen en espejo y la divide en dos
# mitades (persona A y persona B). Cada mitad empieza BLOQUEADA: la persona tiene que
# enseñar sus 4 tarjetas en orden dentro del recuadro para desbloquearla.
# Teclas: 'r' vuelve a bloquear las dos mitades y olvida lo enseñado, 'q' sale.

import os
import time
import cv2
import numpy as np
import config
import patrones
import seguridad

VERDE, GRIS, ROJO, BLANCO = (0, 220, 0), (200, 200, 200), (0, 0, 255), (255, 255, 255)
COLOR_PERSONA = [(0, 165, 255), (255, 150, 50)]   # A naranja, B azul
LADO_ICONO = 50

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

# Los mapas de corrección se calculan una sola vez (así va más rápido que undistort en cada frame)
mapa_x, mapa_y = cv2.initUndistortRectifyMap(K, dist, None, K, (ancho, alto), cv2.CV_16SC2)

estados = [seguridad.nuevo_estado(config.CONTRASENA_A), seguridad.nuevo_estado(config.CONTRASENA_B)]


def dibujar_seguridad(vista, x0, estado, figura, t):
    """Dibuja en la mitad que empieza en x0 el estado del sistema de seguridad."""
    x, y, lado = patrones.zona_tarjeta(vista[:, x0:x0 + mitad])
    x += x0
    if seguridad.mostrando_incorrecto(estado, t):
        cv2.putText(vista, "INCORRECTO", (x - 20, y - 60), cv2.FONT_HERSHEY_SIMPLEX, 1.3, ROJO, 3)
    else:
        cv2.putText(vista, "BLOQUEADO", (x, y - 60), cv2.FONT_HERSHEY_SIMPLEX, 1.3, BLANCO, 3)
    color = VERDE if figura else GRIS
    cv2.rectangle(vista, (x, y), (x + lado, y + lado), color, 3)
    cv2.putText(vista, figura or "ensena tu tarjeta", (x, y - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

    # 4 casillas debajo del recuadro con las tarjetas ya metidas
    hueco = 10
    x_casilla = x + (lado - 4 * LADO_ICONO - 3 * hueco) // 2
    y_casilla = y + lado + 20
    for i in range(len(estado["contrasena"])):
        xi = x_casilla + i * (LADO_ICONO + hueco)
        if i < len(estado["secuencia"]):
            vista[y_casilla:y_casilla + LADO_ICONO, xi:xi + LADO_ICONO] = iconos[estado["secuencia"][i]]
        cv2.rectangle(vista, (xi, y_casilla), (xi + LADO_ICONO, y_casilla + LADO_ICONO), BLANCO, 2)


fps = 0
t_anterior = time.time()

while True:
    ok, frame = cap.read()
    if not ok:
        print("La cámara no da imagen")
        break

    frame = cv2.remap(frame, mapa_x, mapa_y, cv2.INTER_LINEAR)  # quitar distorsión
    frame = cv2.flip(frame, 1)                                   # vista espejo
    vista = frame.copy()                                         # aquí se dibuja; frame queda limpio
    t = time.time()

    for i, x0 in enumerate([0, mitad]):
        if not estados[i]["desbloqueado"]:
            # Sistema de seguridad
            x, y, lado = patrones.zona_tarjeta(frame[:, x0:x0 + mitad])
            figura, _ = patrones.detectar_figura(frame[y:y + lado, x0 + x:x0 + x + lado])
            seguridad.actualizar(estados[i], figura, t)
            dibujar_seguridad(vista, x0, estados[i], figura, t)
        else:
            # Aquí irá el procesado de cada mitad (manos, letras...)
            cv2.putText(vista, "DESBLOQUEADO", (x0 + 20, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, VERDE, 2)

    # FPS suavizados para que el número no baile
    fps = 0.9 * fps + 0.1 * (1 / max(t - t_anterior, 1e-6))
    t_anterior = t

    cv2.line(vista, (mitad, 0), (mitad, alto), BLANCO, 2)
    cv2.putText(vista, "Persona A", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, COLOR_PERSONA[0], 2)
    cv2.putText(vista, "Persona B", (mitad + 20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, COLOR_PERSONA[1], 2)
    cv2.putText(vista, f"FPS: {fps:.1f}", (ancho - 180, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

    cv2.imshow("SignaVoz", vista)
    tecla = cv2.waitKey(1) & 0xFF
    if tecla == ord('r'):
        estados = [seguridad.reset(estado) for estado in estados]
    elif tecla == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
