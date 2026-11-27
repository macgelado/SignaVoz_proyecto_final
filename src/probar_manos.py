# Prueba en vivo de la detección de manos y el conteo de dedos (con los guantes puestos).
# No hace falta desbloquear con las tarjetas: se ve directamente la persona A (mitad izquierda).
# Ventanas:
#   - "manos": la cámara con el recuadro de cada mano, sus dedos y la letra que formarían
#   - "pasos": para cada mano, la máscara, la palma (azul), los dedos (naranja) y las
#     manchas contadas (verde = dedo, rojo = descartada)
# Teclas: 'g' guarda los pasos en results/manos (para el informe), 'q' sale.

import os
import cv2
import numpy as np
import config
import manos
import dedos
import alfabeto

datos = np.load(config.ARCHIVO_CALIBRACION)
cap = cv2.VideoCapture(config.CAMARA, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.ANCHO)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.ALTO)
ok, frame = cap.read()
alto, ancho = frame.shape[:2]
mitad = ancho // 2
mapa_x, mapa_y = cv2.initUndistortRectifyMap(datos["K"], datos["dist"], None, datos["K"], (ancho, alto), cv2.CV_16SC2)
valida = manos.zona_valida(mapa_x, mapa_y, ancho, alto)

carpeta = os.path.join(config.CARPETA_RESULTADOS, "manos")
os.makedirs(carpeta, exist_ok=True)
n_guardadas = 0
manos_a = [manos.nueva_mano(), manos.nueva_mano()]


def panel_pasos(recorte, pasos, n):
    """Dibujo de los pasos del conteo de dedos de una mano, a 200 x 200."""
    if recorte.size == 0 or "centro" not in pasos:
        return np.zeros((200, 600, 3), np.uint8)
    recorte = pasos["mano"]          # la mano ya reducida, con agujeros rellenos y margen
    color = cv2.cvtColor(recorte // 3, cv2.COLOR_GRAY2BGR)
    color[pasos["palma"] > 0] = (150, 80, 0)
    color[pasos["dedos"] > 0] = (0, 180, 255)
    for (x, y, w, h), es_dedo in pasos["manchas"]:
        cv2.rectangle(color, (x, y), (x + w, y + h), (0, 255, 0) if es_dedo else (0, 0, 255), 1)
    cx, cy = pasos["centro"]
    cv2.circle(color, (int(cx), int(cy)), 3, (255, 255, 255), -1)
    a = cv2.resize(cv2.cvtColor(recorte, cv2.COLOR_GRAY2BGR), (200, 200), interpolation=cv2.INTER_NEAREST)
    b = cv2.resize(color, (200, 200), interpolation=cv2.INTER_NEAREST)
    c = np.zeros((200, 200, 3), np.uint8)
    cv2.putText(c, f"{n} dedos", (20, 110), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (255, 255, 255), 2)
    return np.hstack([a, b, c])


while True:
    ok, frame = cap.read()
    if not ok:
        print("La cámara no da imagen")
        break
    frame = cv2.flip(cv2.remap(frame, mapa_x, mapa_y, cv2.INTER_LINEAR), 1)
    vista = frame.copy()

    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    mascara = manos.segmentar_guantes(hsv, valida)
    manos.actualizar_manos(manos_a, hsv, mascara, 0, mitad)
    izq, der = manos.izquierda_y_derecha(manos_a)

    paneles, cuenta, guardar = [], [], []
    for nombre, mano in (("izquierda", izq), ("derecha", der)):
        if mano is None:
            cuenta.append(None)
            paneles.append(np.zeros((200, 600, 3), np.uint8))
            continue
        recorte = mano["recorte"]
        n, pasos = dedos.contar_dedos(recorte)
        cuenta.append(n)
        paneles.append(panel_pasos(recorte, pasos, n))
        guardar.append((nombre, recorte, paneles[-1]))
        x, y, w, h = mano["ventana"]
        cv2.rectangle(vista, (x, y), (x + w, y + h), (0, 255, 0), 3)
        cv2.putText(vista, f"{nombre}: {n}", (x, max(y - 10, 25)), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

    if None not in cuenta:
        tipo, valor = alfabeto.gesto_a_accion(*cuenta)
        texto = valor.replace("Ñ", "N~") if tipo == "letra" else valor.upper()
        cv2.putText(vista, f"gesto -> {texto}", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (255, 255, 255), 3)
    cv2.line(vista, (mitad, 0), (mitad, alto), (255, 255, 255), 2)
    cv2.putText(vista, "Persona A: pon las dos manos en esta mitad", (20, alto - 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

    cv2.imshow("manos", cv2.resize(vista, (ancho // 2 * 3 // 2, alto // 2 * 3 // 2)))
    cv2.imshow("mascara", cv2.resize(mascara, (ancho // 3, alto // 3)))
    cv2.imshow("pasos (arriba mano izquierda, abajo derecha)", np.vstack(paneles))

    tecla = cv2.waitKey(1) & 0xFF
    if tecla == ord('g'):
        cv2.imwrite(os.path.join(carpeta, f"{n_guardadas:02d}_camara.png"), vista[:, :mitad])
        cv2.imwrite(os.path.join(carpeta, f"{n_guardadas:02d}_mascara.png"), mascara[:, :mitad])
        for nombre, recorte, panel in guardar:
            cv2.imwrite(os.path.join(carpeta, f"{n_guardadas:02d}_{nombre}_pasos.png"), panel)
        print("Guardado en", carpeta)
        n_guardadas += 1
    elif tecla == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
