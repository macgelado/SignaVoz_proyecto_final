# Detección y seguimiento de las manos (con guantes de color).
#
# 1. Segmentación por color (labs 1 y 3): HSV + inRange con el color del guante,
#    y apertura + cierre para limpiar la máscara.
# 2. Manchas: en la mitad de cada persona se separan las manchas de guante, cada una
#    con sus propios píxeles (componentes conexas: es lo mismo que rellenar cada mancha
#    con floodFill, como en dedos.py, pero de una vez). Las dos más grandes son las manos.
#    Así el recuadro de una mano nunca se come la otra, aunque estén cerca.
# 3. Seguimiento (lab 5): para cada mano, meanShift sobre la retroproyección del
#    histograma del tono del guante dice dónde se ha movido, y un filtro de Kalman de
#    velocidad constante suaviza la posición y la predice si la mano se pierde un momento.
#    A cada mano se le asigna la mancha en la que cae ese punto.
#
# Cada mano es un diccionario ("estado de la mano"); cada persona tiene dos.

import cv2
import numpy as np
import config

KERNEL = np.ones((5, 5), np.uint8)
CRITERIO_MEANSHIFT = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 10, 1)


def zona_valida(mapa_x, mapa_y, ancho: int, alto: int) -> np.ndarray:
    """Máscara de la parte de la imagen que tiene contenido después de quitar la distorsión.
    remap deja unas franjas negras en los bordes que, con guantes negros, parecerían guantes."""
    blanco = np.full((alto, ancho), 255, np.uint8)
    valida = cv2.flip(cv2.remap(blanco, mapa_x, mapa_y, cv2.INTER_NEAREST), 1)
    return cv2.erode(valida, np.ones((15, 15), np.uint8))       # un margen por si acaso


def segmentar_guantes(hsv: np.ndarray, valida: np.ndarray = None) -> np.ndarray:
    """Máscara con los guantes en blanco (inRange + apertura + cierre).
    valida: zona de la imagen donde buscar (ver zona_valida)."""
    mascara = cv2.inRange(hsv, np.array(config.GUANTE_MIN), np.array(config.GUANTE_MAX))
    if valida is not None:
        mascara = cv2.bitwise_and(mascara, valida)
    mascara = cv2.morphologyEx(mascara, cv2.MORPH_OPEN, KERNEL)
    mascara = cv2.morphologyEx(mascara, cv2.MORPH_CLOSE, KERNEL)
    return mascara


def manchas_de_guante(mascara: np.ndarray, x0: int, x1: int) -> list:
    """Manchas de guante de la mitad x0..x1 con al menos MIN_PIXELES_MANO píxeles, de mayor
    a menor. Cada una: {"ventana": (x, y, w, h), "centro": (cx, cy), "recorte": su máscara}."""
    mitad = mascara[:, x0:x1]
    n, etiquetas, stats, centros = cv2.connectedComponentsWithStats(mitad)
    manchas = []
    for i in range(1, n):                                  # la etiqueta 0 es el fondo
        x, y, w, h, area = stats[i]
        # Tiene que parecer una mano: bastante grande, no muy estrecha (una raya de la pared,
        # un mechón de pelo) y que llene una buena parte de su recuadro (una raya en diagonal
        # o el marco de una ventana ocupan muy poco del suyo)
        if area < config.MIN_PIXELES_MANO or min(w, h) < config.MIN_LADO_MANO:
            continue
        if area / (w * h) < config.MIN_RELLENO_MANO:
            continue
        recorte = np.where(etiquetas[y:y + h, x:x + w] == i, 255, 0).astype(np.uint8)
        manchas.append({"ventana": (x + x0, y, w, h), "centro": (centros[i][0] + x0, centros[i][1]),
                        "recorte": recorte, "area": area})
    manchas.sort(key=lambda m: m["area"], reverse=True)
    return manchas[:2]


def nueva_mano() -> dict:
    """Estado de una mano que todavía no se está siguiendo."""
    return {"activa": False, "ventana": None, "recorte": None, "kalman": None, "hist": None,
            "frames_perdida": 0}


def empezar_a_seguir(mano: dict, hsv: np.ndarray, mancha: dict):
    """Prepara el seguimiento como en el lab 5: histograma del tono del guante dentro
    de la mancha y filtro de Kalman con la posición (x, y) y la velocidad (vx, vy)."""
    x, y, w, h = mancha["ventana"]
    c = config.CANAL_SEGUIMIENTO                  # 0 = tono (guantes de color), 2 = brillo (negros)
    rango = [0, 180] if c == 0 else [0, 256]
    hist = cv2.calcHist([hsv[y:y + h, x:x + w]], [c], mancha["recorte"], [rango[1]], rango)
    cv2.normalize(hist, hist, 0, 255, cv2.NORM_MINMAX)

    kf = cv2.KalmanFilter(4, 2)
    kf.measurementMatrix = np.array([[1, 0, 0, 0],
                                     [0, 1, 0, 0]], np.float32)
    kf.transitionMatrix = np.array([[1, 0, 1, 0],
                                    [0, 1, 0, 1],
                                    [0, 0, 1, 0],
                                    [0, 0, 0, 1]], np.float32)
    kf.processNoiseCov = np.eye(4, dtype=np.float32) * 0.03
    cx, cy = mancha["centro"]
    kf.statePost = np.array([[cx], [cy], [0], [0]], np.float32)
    kf.errorCovPost = np.eye(4, dtype=np.float32)

    mano.update(activa=True, ventana=mancha["ventana"], recorte=mancha["recorte"], kalman=kf,
                hist=hist, frames_perdida=0)


def dentro_de_la_imagen(ventana: tuple, limites: tuple, alto: int) -> tuple:
    """Mueve (y si hace falta encoge) la ventana para que quede dentro de las columnas
    limites = (x_min, x_max) y de las filas 0..alto."""
    x, y, w, h = ventana
    w, h = int(min(max(w, 10), limites[1] - limites[0])), int(min(max(h, 10), alto))
    x = int(np.clip(x, limites[0], limites[1] - w))
    y = int(np.clip(y, 0, alto - h))
    return x, y, w, h


def donde_esta(mano: dict, hsv: np.ndarray, mascara: np.ndarray, limites: tuple) -> tuple:
    """meanShift (lab 5) en una zona alrededor de la última ventana: punto (x, y) al que
    se ha movido la mano. Solo en esa zona, porque la mano no salta entre dos frames."""
    alto = hsv.shape[0]
    x, y, w, h = dentro_de_la_imagen(mano["ventana"], limites, alto)
    xa, ya = max(x - w, limites[0]), max(y - h, 0)
    xb, yb = min(x + 2 * w, limites[1]), min(y + 2 * h, alto)
    c = config.CANAL_SEGUIMIENTO
    retro = cv2.calcBackProject([hsv[ya:yb, xa:xb]], [c], mano["hist"], [0, 180] if c == 0 else [0, 256], 1)
    retro = cv2.bitwise_and(retro, mascara[ya:yb, xa:xb])   # quitar lo que no es guante
    _, (x, y, w, h) = cv2.meanShift(retro, (x - xa, y - ya, w, h), CRITERIO_MEANSHIFT)
    return x + xa + w / 2, y + ya + h / 2


def actualizar_manos(manos: list, hsv: np.ndarray, mascara: np.ndarray, x0: int, x1: int):
    """Detecta y sigue las dos manos de una persona, que ocupa las columnas x0..x1."""
    manchas = manchas_de_guante(mascara, x0, x1)
    libres = list(range(len(manchas)))

    for mano in manos:
        if not mano["activa"]:
            continue
        prediccion = mano["kalman"].predict()
        px, py = donde_esta(mano, hsv, mascara, (x0, x1))

        # Mancha de esta mano: la que contiene el punto de meanShift o, si no, la más cercana
        elegida = None
        for i in libres:
            x, y, w, h = manchas[i]["ventana"]
            if x <= px <= x + w and y <= py <= y + h:
                elegida = i
                break
        if elegida is None and libres:
            distancias = [np.hypot(manchas[i]["centro"][0] - px, manchas[i]["centro"][1] - py) for i in libres]
            if min(distancias) < 1.5 * max(mano["ventana"][2], mano["ventana"][3]):
                elegida = libres[int(np.argmin(distancias))]

        if elegida is not None:
            mancha = manchas[elegida]
            libres.remove(elegida)
            mano["kalman"].correct(np.array([[mancha["centro"][0]], [mancha["centro"][1]]], np.float32))
            mano.update(ventana=mancha["ventana"], recorte=mancha["recorte"], frames_perdida=0)
        else:
            # No se ve: el recuadro se mueve según la predicción de Kalman
            mano["frames_perdida"] += 1
            mano["recorte"] = None
            x, y, w, h = mano["ventana"]
            ventana = (int(prediccion[0][0] - w / 2), int(prediccion[1][0] - h / 2), w, h)
            mano["ventana"] = dentro_de_la_imagen(ventana, (x0, x1), hsv.shape[0])
            if mano["frames_perdida"] > config.FRAMES_PERDIDA:
                mano.update(nueva_mano())

    # Manchas que no son de ninguna mano seguida: manos nuevas
    for mano in manos:
        if not mano["activa"] and libres:
            empezar_a_seguir(mano, hsv, manchas[libres.pop(0)])


def izquierda_y_derecha(manos: list):
    """Devuelve (mano izquierda, mano derecha) ordenándolas por su x en la imagen (en espejo,
    la izquierda de la persona sale a la izquierda). Si no se ven las dos, devuelve (None, None)."""
    vistas = [m for m in manos if m["activa"] and m["recorte"] is not None]
    if len(vistas) != 2:
        return None, None
    vistas.sort(key=lambda m: m["ventana"][0])
    return vistas[0], vistas[1]
