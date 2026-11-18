# Genera las 4 tarjetas del sistema de seguridad, listas para imprimir.
# Cada tarjeta es blanca con una figura negra gruesa: círculo, corazón, estrella y rayas.
# Las figuras están pensadas para el detector (patrones.py), que usa Hough + Shi-Tomasi:
#   - círculo: ni rectas largas ni esquinas
#   - corazón: pocas esquinas (la punta de abajo y el pico de arriba)
#   - estrella: muchas esquinas (5 puntas + 5 entrantes) en muchas direcciones
#   - rayas: muchas rectas en una sola dirección (los extremos de las barras son cortos)
# Salida: una imagen por tarjeta y una hoja A4 con las 4 para imprimir.

import os
import cv2
import numpy as np
import config

LADO = 600  # px de cada tarjeta (a 150 ppp son 10 cm)
NEGRO = (0, 0, 0)


def tarjeta_vacia() -> np.ndarray:
    return np.full((LADO, LADO, 3), 255, np.uint8)


def dibujar_circulo() -> np.ndarray:
    img = tarjeta_vacia()
    cv2.circle(img, (LADO // 2, LADO // 2), int(LADO * 0.28), NEGRO, -1, cv2.LINE_AA)
    return img


def dibujar_corazon() -> np.ndarray:
    img = tarjeta_vacia()
    # Curva clásica del corazón: x = 16 sen³t, y = 13 cos t - 5 cos 2t - 2 cos 3t - cos 4t
    t = np.linspace(0, 2 * np.pi, 400)
    x = 16 * np.sin(t) ** 3
    y = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    escala = LADO * 0.58 / 32           # el corazón mide 32 unidades de ancho
    puntos = np.stack([LADO / 2 + escala * x,
                       LADO / 2 - escala * (y + 2.5)], axis=1).astype(np.int32)  # el eje y de la imagen va hacia abajo
    cv2.fillPoly(img, [puntos], NEGRO, cv2.LINE_AA)
    return img


def dibujar_estrella() -> np.ndarray:
    img = tarjeta_vacia()
    radio_fuera = LADO * 0.33           # puntas
    radio_dentro = radio_fuera * 0.45   # entrantes (más gordita para que no se pierdan las puntas)
    puntos = []
    for i in range(10):
        r = radio_fuera if i % 2 == 0 else radio_dentro
        a = -np.pi / 2 + i * np.pi / 5  # empieza con una punta hacia arriba
        puntos.append([LADO / 2 + r * np.cos(a), LADO / 2 + 0.03 * LADO + r * np.sin(a)])
    cv2.fillPoly(img, [np.array(puntos, np.int32)], NEGRO, cv2.LINE_AA)
    return img


def dibujar_rayas() -> np.ndarray:
    img = tarjeta_vacia()
    grosor = int(LADO * 0.09)
    margen = int(LADO * 0.20)
    for i in range(3):
        y = int(LADO * (0.30 + 0.20 * i)) - grosor // 2
        cv2.rectangle(img, (margen, y), (LADO - margen, y + grosor), NEGRO, -1)
    return img


DIBUJOS = {"circulo": dibujar_circulo, "corazon": dibujar_corazon,
           "estrella": dibujar_estrella, "rayas": dibujar_rayas}


def hoja_a4(tarjetas: list) -> np.ndarray:
    """Coloca las 4 tarjetas en una hoja A4 a 150 ppp, con línea fina para recortar."""
    hoja = np.full((1754, 1240, 3), 255, np.uint8)
    for i, (nombre, img) in enumerate(tarjetas):
        x = 13 + (i % 2) * (LADO + 14)
        y = 200 + (i // 2) * (LADO + 150)
        hoja[y:y + LADO, x:x + LADO] = img
        cv2.rectangle(hoja, (x, y), (x + LADO - 1, y + LADO - 1), (180, 180, 180), 1)
        cv2.putText(hoja, nombre, (x + 10, y + LADO + 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (150, 150, 150), 2)
    return hoja


if __name__ == "__main__":
    os.makedirs(config.CARPETA_TARJETAS, exist_ok=True)
    tarjetas = [(nombre, DIBUJOS[nombre]()) for nombre in config.FIGURAS]
    for nombre, img in tarjetas:
        cv2.imwrite(os.path.join(config.CARPETA_TARJETAS, f"{nombre}.png"), img)
    cv2.imwrite(os.path.join(config.CARPETA_TARJETAS, "hoja_A4.png"), hoja_a4(tarjetas))
    print("Tarjetas guardadas en", config.CARPETA_TARJETAS)
