# Herramienta para elegir el rango de color de los guantes en HSV, como en el lab 1.
# Ponte los guantes y mueve las barras hasta que en la ventana "mascara" salgan
# los guantes en blanco y todo lo demás en negro.
# Teclas: 'p' escribe en la terminal los valores para copiar en config.py, 'q' sale.

import cv2
import numpy as np
import config
import manos

datos = np.load(config.ARCHIVO_CALIBRACION)
cap = cv2.VideoCapture(config.CAMARA, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.ANCHO)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.ALTO)
ok, frame = cap.read()
alto, ancho = frame.shape[:2]
mapa_x, mapa_y = cv2.initUndistortRectifyMap(datos["K"], datos["dist"], None, datos["K"], (ancho, alto), cv2.CV_16SC2)
valida = manos.zona_valida(mapa_x, mapa_y, ancho, alto)   # sin las franjas negras de remap

# Barras deslizantes, empezando en los valores de config.py
cv2.namedWindow("barras")
cv2.resizeWindow("barras", 500, 300)
nombres = ["H min", "S min", "V min", "H max", "S max", "V max"]
iniciales = list(config.GUANTE_MIN) + list(config.GUANTE_MAX)
maximos = [179, 255, 255, 179, 255, 255]   # en OpenCV H va de 0 a 179
for nombre, inicial, maximo in zip(nombres, iniciales, maximos):
    cv2.createTrackbar(nombre, "barras", inicial, maximo, lambda x: None)

kernel = np.ones((5, 5), np.uint8)

while True:
    ok, frame = cap.read()
    if not ok:
        print("La cámara no da imagen")
        break
    frame = cv2.flip(cv2.remap(frame, mapa_x, mapa_y, cv2.INTER_LINEAR), 1)

    valores = [cv2.getTrackbarPos(n, "barras") for n in nombres]
    guante_min, guante_max = np.array(valores[:3]), np.array(valores[3:])

    # Segmentación por color: HSV + inRange (lab 1) y apertura + cierre (lab 3)
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    mascara = cv2.bitwise_and(cv2.inRange(hsv, guante_min, guante_max), valida)
    mascara = cv2.morphologyEx(mascara, cv2.MORPH_OPEN, kernel)
    mascara = cv2.morphologyEx(mascara, cv2.MORPH_CLOSE, kernel)
    resultado = cv2.bitwise_and(frame, frame, mask=mascara)

    # Línea que separa a la persona A de la B
    for img in (frame, resultado):
        cv2.line(img, (ancho // 2, 0), (ancho // 2, alto), (255, 255, 255), 2)

    pequena = lambda img: cv2.resize(img, (ancho // 2, alto // 2))
    cv2.imshow("camara", pequena(frame))
    cv2.imshow("mascara", pequena(mascara))
    cv2.imshow("resultado", pequena(resultado))

    tecla = cv2.waitKey(1) & 0xFF
    if tecla == ord('p'):
        print(f"GUANTE_MIN = {tuple(int(v) for v in guante_min)}")
        print(f"GUANTE_MAX = {tuple(int(v) for v in guante_max)}")
    elif tecla == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
