# Detector de patrones del sistema de seguridad.
# Recibe el recorte de la zona donde se enseña la tarjeta y dice qué figura hay.
#
# Pasos:
#   1. Escala de grises + GaussianBlur para quitar ruido (labs 1 y 3)
#   2. Binarización con umbral fijo (lab 3): ¿es papel blanco o no?
#      Si casi no hay papel blanco en la zona, no hay tarjeta (countNonZero, lab 1).
#   3. Apertura y cierre para limpiar la máscara (lab 3), y floodFill desde el borde
#      (lab 1): se borra todo lo que no es papel y toca el borde de la zona (fondo,
#      mano...). Solo queda lo que está rodeado de papel: la figura.
#   4. Canny sobre la figura -> bordes, y HoughLinesP -> rectas largas (lab 4)
#   5. Harris (lab 4): ¿tiene la figura alguna esquina de verdad?
#      Si la tiene, Shi-Tomasi (goodFeaturesToTrack, labs 4 y 5) cuenta cuántas.
#   6. Decisión (valores medidos en simulación):
#        figura     rectas largas            esquinas
#        círculo    ninguna                  0
#        corazón    -                        1 - 5   (sobre todo 2: punta de abajo y pico de arriba)
#        estrella   ninguna (lados cortos)   7 o más (5 puntas + 5 entrantes)
#        rayas      3 o más, todas paralelas 5 o más (4 por barra)
#      Si no encaja en ninguna fila se devuelve None (mejor no decidir que equivocarse).

import cv2
import numpy as np
import config


def todas_paralelas(rectas, tolerancia: float) -> bool:
    """True si todas las rectas tienen el mismo ángulo que la primera (± tolerancia, en grados)."""
    angulos = [np.degrees(np.arctan2(y2 - y1, x2 - x1)) % 180 for x1, y1, x2, y2 in rectas]
    for a in angulos:
        diferencia = abs(a - angulos[0])
        diferencia = min(diferencia, 180 - diferencia)   # 2° y 178° son casi la misma dirección
        if diferencia > tolerancia:
            return False
    return True


def clasificar(n_rectas: int, paralelas: bool, n_esquinas: int):
    """Tabla de decisión de la cabecera del archivo."""
    if n_rectas >= 3 and paralelas and n_esquinas >= 5:
        return "rayas"
    if n_rectas == 0 and n_esquinas >= 7:
        return "estrella"
    if 1 <= n_esquinas <= 5:
        return "corazon"
    if n_rectas == 0 and n_esquinas == 0:
        return "circulo"
    return None


def detectar_figura(zona: np.ndarray) -> tuple:
    """Devuelve (figura o None, pasos) donde 'pasos' es un diccionario con las
    imágenes intermedias y los datos, para depurar y para las figuras del informe."""
    lado = zona.shape[0]

    # 1. Gris y suavizado
    gris = cv2.cvtColor(zona, cv2.COLOR_BGR2GRAY)
    gris = cv2.GaussianBlur(gris, (5, 5), 0)

    # 2. Binarización: lo que NO es papel blanco (figura, fondo, mano...) en blanco
    _, binaria = cv2.threshold(gris, config.UMBRAL_PAPEL, 255, cv2.THRESH_BINARY_INV)
    fraccion_papel = 1 - cv2.countNonZero(binaria) / binaria.size

    # 3. Limpiar con apertura (quita puntitos de ruido) y cierre (tapa agujeros), y
    #    después quitar con floodFill todo lo que toca el borde de la zona.
    #    Se añade un marco de 1 px blanco para que el floodFill empiece en todo el borde.
    kernel = np.ones((5, 5), np.uint8)
    figura_mask = cv2.morphologyEx(binaria, cv2.MORPH_OPEN, kernel)
    figura_mask = cv2.morphologyEx(figura_mask, cv2.MORPH_CLOSE, kernel)
    figura_mask = cv2.copyMakeBorder(figura_mask, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=255)
    cv2.floodFill(figura_mask, None, (0, 0), 0)
    figura_mask = figura_mask[1:-1, 1:-1]
    fraccion_figura = cv2.countNonZero(figura_mask) / figura_mask.size

    # 4. Bordes y rectas largas
    bordes = cv2.Canny(figura_mask, config.CANNY_BAJO, config.CANNY_ALTO)
    rectas = cv2.HoughLinesP(bordes, 1, np.pi / 180, config.HOUGH_VOTOS,
                             minLineLength=int(config.HOUGH_LONGITUD_MIN * lado),
                             maxLineGap=config.HOUGH_HUECO_MAX)
    # reshape(-1, 4): OpenCV 4 devuelve (N, 1, 4) y OpenCV 5 (N, 4); así vale para los dos
    rectas = [] if rectas is None else rectas.reshape(-1, 4)
    paralelas = len(rectas) > 0 and todas_paralelas(rectas, config.TOLERANCIA_ANGULO)

    # 5. Esquinas. goodFeaturesToTrack acepta las esquinas que superan qualityLevel por
    #    la MEJOR esquina de la imagen; en un círculo, que no tiene ninguna, aceptaría
    #    puntos cualquiera del borde. Por eso primero se mira con Harris si hay alguna
    #    esquina de verdad. La máscara siempre vale 0 o 255, así que la respuesta de
    #    Harris no depende de la luz y se puede comparar con un umbral fijo.
    suave = cv2.GaussianBlur(figura_mask, (5, 5), 0)
    harris = cv2.cornerHarris(np.float32(suave), 7, 3, 0.04)
    esquinas = None
    if harris.max() > config.UMBRAL_HARRIS:
        esquinas = cv2.goodFeaturesToTrack(suave, maxCorners=20, qualityLevel=0.1,
                                           minDistance=int(lado * 0.06), blockSize=7)
    esquinas = [] if esquinas is None else np.intp(esquinas).reshape(-1, 2)

    # 6. Decisión (si la figura es muy pequeña o no hay papel blanco, no hay tarjeta)
    figura = None
    if fraccion_figura >= config.MIN_FIGURA and fraccion_papel >= config.MIN_PAPEL:
        figura = clasificar(len(rectas), paralelas, len(esquinas))

    # Imagen con las rectas (rojo) y las esquinas (naranja) dibujadas
    dibujo = zona.copy()
    for x1, y1, x2, y2 in rectas:
        cv2.line(dibujo, (int(x1), int(y1)), (int(x2), int(y2)), (0, 0, 255), 2)
    for x, y in esquinas:
        cv2.circle(dibujo, (int(x), int(y)), 5, (0, 165, 255), -1)

    pasos = {"gris": gris, "binaria": binaria, "figura": figura_mask, "bordes": bordes,
             "dibujo": dibujo, "n_rectas": len(rectas), "paralelas": paralelas,
             "n_esquinas": len(esquinas), "fraccion_figura": fraccion_figura,
             "fraccion_papel": fraccion_papel, "harris_max": float(harris.max())}
    return figura, pasos


def zona_tarjeta(mitad: np.ndarray) -> tuple:
    """Recuadro centrado en una mitad de la imagen donde se enseña la tarjeta: (x, y, lado)."""
    alto, ancho = mitad.shape[:2]
    lado = config.LADO_ZONA
    return (ancho - lado) // 2, (alto - lado) // 2, lado
