# Conteo de dedos levantados en una mano (máscara del guante recortada a la mano).
#
# Idea (morfología del lab 3 y floodFill del lab 1):
#   1. Apertura con un kernel grande y redondo (FRACCION_PALMA del tamaño de la mano):
#      los dedos son más estrechos que el kernel y desaparecen; la palma se queda.
#   2. Dedos = mano - palma (algo dilatada, para no dejar restos en su borde).
#   3. Se cuentan las manchas que quedan con floodFill: se busca un píxel blanco, se
#      rellena su mancha de negro (floodFill dice cuántos píxeles ha rellenado y el
#      rectángulo que ocupa) y se repite hasta que no queden. Una mancha es un dedo si:
#        - es suficientemente grande (no es ruido),
#        - es suficientemente larga (no es un resto del borde de la palma),
#        - no está claramente por debajo de la palma (eso es la muñeca o el puño del guante).
#   4. Por si dos dedos se tocan en la base (una sola mancha), también se cuentan los
#      dedos que cruza una circunferencia grande alrededor de la palma, donde ya están
#      separados, y se queda el número mayor.
#   Antes de todo se rellenan los agujeros de la máscara con floodFill (lab 1).

import cv2
import numpy as np
import config


def cruces_circunferencia(dedos: np.ndarray, cx: float, cy: float, radio: float) -> int:
    """Cuántos dedos cruza la circunferencia de centro (cx, cy) y ese radio.
    Lejos de la palma (cerca de las puntas) los dedos están separados aunque en la base
    se toquen, así que cada tramo blanco de la circunferencia es un dedo.
    Se ignora la parte de abajo (±35° alrededor de "hacia abajo"): la muñeca."""
    angulos = np.radians(np.arange(0, 360, 2))
    xs = (cx + radio * np.cos(angulos)).astype(int)
    ys = (cy + radio * np.sin(angulos)).astype(int)     # en la imagen, y crece hacia abajo
    dentro = (xs >= 0) & (xs < dedos.shape[1]) & (ys >= 0) & (ys < dedos.shape[0])
    blanco = np.zeros(len(angulos), bool)
    blanco[dentro] = dedos[ys[dentro], xs[dentro]] > 0
    blanco[np.abs(np.degrees(angulos) - 90) < 35] = False
    # Un tramo empieza donde se pasa de negro a blanco (np.roll: la circunferencia es cerrada)
    return int(np.sum(blanco & ~np.roll(blanco, 1)))


def contar_dedos(mascara_mano: np.ndarray) -> tuple:
    """Devuelve (número de dedos 0-5 o None, pasos) para la máscara recortada de una mano.
    'pasos' tiene las imágenes intermedias, para depurar y para el informe."""
    # Se reduce la mano a ~100 px de lado: contar dedos no depende del tamaño, y la
    # morfología con kernels grandes es lenta en imágenes grandes.
    escala = 100 / max(mascara_mano.shape)
    if escala < 1:
        mascara_mano = cv2.resize(mascara_mano, None, fx=escala, fy=escala, interpolation=cv2.INTER_NEAREST)
    # Un margen negro alrededor, para que la morfología no se coma lo que toca el borde
    mascara_mano = cv2.copyMakeBorder(mascara_mano, 6, 6, 6, 6, cv2.BORDER_CONSTANT, value=0)
    alto, ancho = mascara_mano.shape
    k = max(3, int(config.FRACCION_PALMA * min(alto, ancho)))
    redondo = lambda d: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d))

    # 0. Rellenar agujeros (como en el lab 1): se rellena el fondo desde una esquina;
    #    lo que sigue negro después es un agujero dentro de la mano.
    fondo = cv2.copyMakeBorder(mascara_mano, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0)
    cv2.floodFill(fondo, None, (0, 0), 255)
    agujeros = cv2.bitwise_not(fondo[1:-1, 1:-1])
    mascara_mano = cv2.bitwise_or(mascara_mano, agujeros)

    # 1. Palma: apertura con un kernel grande y redondo (borra los dedos)
    palma = cv2.morphologyEx(mascara_mano, cv2.MORPH_OPEN, redondo(k))
    area_palma = cv2.countNonZero(palma)
    if area_palma == 0:
        return None, {"palma": palma, "dedos": palma, "manchas": []}

    # Centro de la palma: la zona que sobrevive a una erosión fuerte (la parte más "gorda")
    nucleo = cv2.erode(palma, redondo(k))
    if cv2.countNonZero(nucleo) == 0:
        nucleo = palma
    ys, xs = np.nonzero(nucleo)
    cx, cy = xs.mean(), ys.mean()
    radio = np.sqrt(area_palma / np.pi)

    # 2. Dedos: lo que queda de la mano fuera de la palma. La palma se dilata bastante
    #    para cortar los dedos un poco por encima de su base, donde ya están separados.
    palma_grande = cv2.dilate(palma, redondo(max(3, k // 2)))
    dedos = cv2.bitwise_and(mascara_mano, cv2.bitwise_not(palma_grande))

    # 3. Contar manchas con floodFill
    restos = dedos.copy()
    manchas = []
    n = 0
    while True:
        puntos = np.argwhere(restos > 0)
        if len(puntos) == 0:
            break
        y, x = puntos[0]
        area, _, _, (rx, ry, rw, rh) = cv2.floodFill(restos, None, (int(x), int(y)), 0)
        largo = max(rw, rh)
        centro_y = ry + rh / 2
        es_dedo = (area >= config.MIN_AREA_DEDO * area_palma and largo >= config.MIN_LARGO_DEDO * radio
                   and centro_y < cy + 0.5 * radio)
        manchas.append(((rx, ry, rw, rh), es_dedo))
        n += es_dedo

    # 4. Si dos dedos se tocan en la base forman una sola mancha. Lejos de la palma ya
    #    están separados: se cuentan también los cruces con circunferencias grandes
    #    (solo sobre las manchas que son dedos) y se queda el número mayor.
    solo_dedos = np.zeros_like(dedos)
    for (rx, ry, rw, rh), es_dedo in manchas:
        if es_dedo:
            solo_dedos[ry:ry + rh, rx:rx + rw] = dedos[ry:ry + rh, rx:rx + rw]
    cruces = [cruces_circunferencia(solo_dedos, cx, cy, f * radio) for f in (1.6, 1.9, 2.2)]
    n = max([n] + cruces)

    pasos = {"mano": mascara_mano, "palma": palma, "dedos": dedos, "centro": (cx, cy), "radio": radio,
             "manchas": manchas,
             "cruces": cruces}
    return min(n, 5), pasos
