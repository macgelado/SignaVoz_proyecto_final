# Prueba en vivo del detector de patrones.
# Enseña una tarjeta dentro del recuadro de tu mitad de la pantalla.
# Teclas: 'g' guarda los pasos intermedios en results/patrones (para el informe), 'q' sale.

import os
import cv2
import numpy as np
import config
import patrones

datos = np.load(config.ARCHIVO_CALIBRACION)
cap = cv2.VideoCapture(config.CAMARA, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.ANCHO)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.ALTO)
ok, frame = cap.read()
alto, ancho = frame.shape[:2]
mapa_x, mapa_y = cv2.initUndistortRectifyMap(datos["K"], datos["dist"], None, datos["K"], (ancho, alto), cv2.CV_16SC2)

carpeta = os.path.join(config.CARPETA_RESULTADOS, "patrones")
os.makedirs(carpeta, exist_ok=True)
n_guardadas = 0


def panel(img, texto):
    """Pasa a color, reduce y pone un título, para montar la ventana de pasos."""
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    img = cv2.resize(img, (200, 200))
    cv2.putText(img, texto, (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 200, 0), 2)
    return img


while True:
    ok, frame = cap.read()
    if not ok:
        print("La cámara no da imagen")
        break
    frame = cv2.flip(cv2.remap(frame, mapa_x, mapa_y, cv2.INTER_LINEAR), 1)
    vista = frame.copy()
    mitad = ancho // 2
    filas_pasos = []

    for i, x0 in enumerate([0, mitad]):
        x, y, lado = patrones.zona_tarjeta(frame[:, x0:x0 + mitad])
        zona = frame[y:y + lado, x0 + x:x0 + x + lado]
        figura, pasos = patrones.detectar_figura(zona)

        color = (0, 255, 0) if figura else (200, 200, 200)
        cv2.rectangle(vista, (x0 + x, y), (x0 + x + lado, y + lado), color, 3)
        cv2.putText(vista, figura or "-", (x0 + x, y - 15), cv2.FONT_HERSHEY_SIMPLEX, 1.2, color, 3)
        info = (f"rectas {pasos['n_rectas']} {'paralelas' if pasos['paralelas'] else ''}  "
                f"esquinas {pasos['n_esquinas']}  papel {pasos['fraccion_papel']:.0%}")
        cv2.putText(vista, info, (x0 + 20, alto - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        filas_pasos.append(np.hstack([panel(zona, "zona"), panel(pasos["binaria"], "umbral"),
                                      panel(pasos["figura"], "figura"), panel(pasos["bordes"], "canny"),
                                      panel(pasos["dibujo"], figura or "-")]))
        if i == 0:
            pasos_a = (zona, pasos)

    cv2.line(vista, (mitad, 0), (mitad, alto), (255, 255, 255), 2)
    cv2.imshow("SignaVoz - prueba de patrones", vista)
    cv2.imshow("Pasos (arriba persona A, abajo persona B)", np.vstack(filas_pasos))

    tecla = cv2.waitKey(1) & 0xFF
    if tecla == ord('g'):
        zona, pasos = pasos_a
        for nombre, img in [("zona", zona), ("gris", pasos["gris"]), ("umbral", pasos["binaria"]),
                            ("figura", pasos["figura"]), ("canny", pasos["bordes"]), ("resultado", pasos["dibujo"])]:
            cv2.imwrite(os.path.join(carpeta, f"{n_guardadas:02d}_{nombre}.png"), img)
        print("Pasos de la persona A guardados en", carpeta)
        n_guardadas += 1
    elif tecla == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
