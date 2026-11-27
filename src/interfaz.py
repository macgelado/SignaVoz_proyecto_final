# Interfaz de SignaVoz: todo lo que se dibuja encima del vídeo (menos el chat, que está en chat.py).
# Usa el mismo estilo que el chat: fuentes de Windows con PIL (con tildes y Ñ), los colores
# de cada persona (A rosa, B morado) y paneles morado oscuro semitransparentes.
#
#   - Arriba: el nombre de cada persona con su estado, y los FPS en el centro.
#   - Mitad bloqueada: el recuadro para enseñar la tarjeta y las 4 casillas de la contraseña.
#   - Mitad desbloqueada: un recuadro en cada mano con sus dedos, la letra que se está
#     formando con una barra que se llena, y la chuleta del alfabeto.

import os
import cv2
import numpy as np
from PIL import Image, ImageDraw
import config
import alfabeto
import patrones
import seguridad
from chat import (NOMBRE_PERSONA, COLOR_PERSONA_RGB, CLARO_PERSONA_RGB, ROSA, MORADO, LILA,
                  BLANCO_RGB, _fuente as fuente)

PANEL = (40, 14, 56, 205)          # morado oscuro semitransparente (el mismo de los borradores del chat)
PANEL_SUAVE = (40, 14, 56, 140)
VERDE = (90, 225, 150)
ROJO = (255, 90, 110)
GRIS = (200, 185, 215)
NOMBRE_FIGURA = {"circulo": "círculo", "corazon": "corazón", "estrella": "estrella", "rayas": "rayas"}
ORDEN_CORTA = {"reposo": "—", "espacio": "espacio", "borrar": "borrar", "enviar": "enviar",
               "borrar palabra": "b. palabra", "bloquear": "bloquear"}
LADO_ICONO = 54

# Iconos de las tarjetas (para las casillas de la contraseña)
_iconos = {}


def icono(figura: str) -> Image.Image:
    if figura not in _iconos:
        img = cv2.imread(os.path.join(config.CARPETA_TARJETAS, f"{figura}.png"))
        img = cv2.resize(img, (LADO_ICONO - 8, LADO_ICONO - 8), interpolation=cv2.INTER_AREA)
        _iconos[figura] = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    return _iconos[figura]


def con_alfa(color, alfa: int = 255):
    return tuple(color[:3]) + (alfa,)


def texto_centrado(d, x, y, texto, tamano, color, negrita=True):
    d.text((x, y), texto, font=fuente(tamano, negrita), fill=color, anchor="mm")


# ------------------------------------------------------------------ partes

# Las partes que casi no cambian (cabeceras y chuleta) se dibujan una vez y se guardan:
# dibujar tanto texto en cada frame bajaría los FPS.
_guardadas = {}


def guardada(clave, ancho, alto, dibujo):
    """Imagen RGBA de ancho x alto hecha con dibujo(d) la primera vez y reutilizada después."""
    if clave not in _guardadas:
        img = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
        dibujo(ImageDraw.Draw(img))
        _guardadas[clave] = img
    return _guardadas[clave]


def cabecera(capa, x0, persona, desbloqueado):
    """Pastilla con el nombre de la persona y su estado."""
    color = COLOR_PERSONA_RGB[persona]
    nombre = f"Persona {'AB'[persona]} · {NOMBRE_PERSONA[persona]}"
    f = fuente(18, True)
    ancho = int(f.getlength(nombre)) + 180

    def dibujo(d):
        d.rounded_rectangle([0, 0, ancho - 1, 40], 20, fill=PANEL, outline=con_alfa(color), width=2)
        d.ellipse([6, 6, 34, 34], fill=con_alfa(color))
        texto_centrado(d, 20, 20, "AB"[persona], 16, BLANCO_RGB)
        d.text((44, 20), nombre, font=f, fill=BLANCO_RGB, anchor="lm")
        estado, c = ("ACTIVA", VERDE) if desbloqueado else ("BLOQUEADA", GRIS)
        d.rounded_rectangle([ancho - 104, 8, ancho - 10, 32], 12, fill=con_alfa(c))
        texto_centrado(d, ancho - 57, 20, estado, 12, (40, 14, 56))

    capa.alpha_composite(guardada(("cabecera", persona, desbloqueado), ancho, 41, dibujo), (x0 + 14, 12))


def pastilla_fps(d, x, fps):
    texto = f"{fps:4.1f} FPS"
    w = fuente(15, True).getlength(texto) + 26
    d.rounded_rectangle([x - w / 2, 14, x + w / 2, 42], 14, fill=con_alfa(MORADO, 230))
    texto_centrado(d, x, 28, texto, 15, BLANCO_RGB)


def pantalla_bloqueada(d, capa, x0, mitad, alto_util, persona, estado, figura, t):
    """Recuadro de la tarjeta y casillas de la contraseña."""
    color = COLOR_PERSONA_RGB[persona]
    x, y, lado = patrones.zona_tarjeta(np.zeros((alto_util, mitad), np.uint8))
    x += x0
    cx = x + lado // 2

    # Título, en un panel para que se lea sobre la pared clara
    incorrecto = seguridad.mostrando_incorrecto(estado, t)
    d.rounded_rectangle([cx - 150, y - 70, cx + 150, y - 12], 18, fill=PANEL,
                        outline=con_alfa(ROJO) if incorrecto else None, width=2)
    if incorrecto:
        texto_centrado(d, cx, y - 50, "Contraseña incorrecta", 20, con_alfa(ROJO))
        texto_centrado(d, cx, y - 28, "vuelve a empezar", 14, (255, 190, 200), negrita=False)
    else:
        texto_centrado(d, cx, y - 50, "Enseña tus tarjetas", 20, BLANCO_RGB)
        texto_centrado(d, cx, y - 28, "en el orden de tu contraseña", 14, LILA, negrita=False)

    # Recuadro: blanco si no hay tarjeta, verde si la reconoce
    c = VERDE if figura else (255, 255, 255)
    d.rounded_rectangle([x, y, x + lado, y + lado], 22, outline=con_alfa(c, 230), width=4)
    if figura:
        nombre = NOMBRE_FIGURA.get(figura, figura)
        w = fuente(16, True).getlength(nombre) + 28
        d.rounded_rectangle([cx - w / 2, y + lado - 18, cx + w / 2, y + lado + 12], 15, fill=con_alfa(VERDE))
        texto_centrado(d, cx, y + lado - 3, nombre, 16, (20, 40, 30))

    # Casillas de la contraseña
    hueco = 12
    n = len(estado["contrasena"])
    xs = cx - (n * LADO_ICONO + (n - 1) * hueco) // 2
    ys = y + lado + 24
    for i in range(n):
        xi = xs + i * (LADO_ICONO + hueco)
        caja = [xi, ys, xi + LADO_ICONO, ys + LADO_ICONO]
        if i < len(estado["secuencia"]):
            d.rounded_rectangle(caja, 12, fill=(255, 255, 255, 255), outline=con_alfa(color), width=3)
            capa.paste(icono(estado["secuencia"][i]), (xi + 4, ys + 4))
        else:
            actual = i == len(estado["secuencia"])
            d.rounded_rectangle(caja, 12, fill=PANEL, outline=con_alfa(color if actual else GRIS, 230),
                                width=3 if actual else 1)
            texto_centrado(d, xi + LADO_ICONO // 2, ys + LADO_ICONO // 2, str(i + 1), 18, LILA)


def recuadro_mano(d, ventana, color, etiqueta):
    x, y, w, h = ventana
    d.rounded_rectangle([x, y, x + w, y + h], 18, outline=con_alfa(color), width=4)
    f = fuente(17, True)
    wt = f.getlength(etiqueta) + 24
    yt = max(y - 34, 58)
    d.rounded_rectangle([x, yt, x + wt, yt + 28], 14, fill=con_alfa(color))
    d.text((x + 12, yt + 14), etiqueta, font=f, fill=BLANCO_RGB, anchor="lm")


def tarjeta_letra(d, cx, persona, gestos):
    """Letra u orden que se está formando, con una barra que se llena."""
    color = COLOR_PERSONA_RGB[persona]
    candidato = gestos["candidato"]
    if candidato is None:
        texto = "Cierra las dos manos" if gestos["esperando_reposo"] else "Haz una letra"
        w = fuente(16, True).getlength(texto) + 32
        d.rounded_rectangle([cx - w / 2, 66, cx + w / 2, 98], 16, fill=PANEL_SUAVE)
        texto_centrado(d, cx, 82, texto, 16, LILA)
        return
    tipo, valor = alfabeto.gesto_a_accion(*candidato)
    d.rounded_rectangle([cx - 75, 64, cx + 75, 184], 22, fill=PANEL, outline=con_alfa(color), width=2)
    if tipo == "letra":
        texto_centrado(d, cx, 116, valor, 64, BLANCO_RGB)
    else:
        texto_centrado(d, cx, 116, valor.upper(), 22, BLANCO_RGB)
    texto_centrado(d, cx, 80, f"{candidato[0]} · {candidato[1]}", 13, LILA, negrita=False)
    # barra de progreso
    progreso = alfabeto.progreso(gestos)
    d.rounded_rectangle([cx - 55, 160, cx + 55, 170], 5, fill=(255, 255, 255, 60))
    if progreso > 0:
        d.rounded_rectangle([cx - 55, 160, cx - 55 + 110 * progreso, 170], 5, fill=con_alfa(color))


COL0, CELDA, FILA_H = 70, 26, 24          # medidas de la chuleta


def fila_chuleta(d, x, y, i, persona, resaltada=False):
    """Una fila de la chuleta (número, orden y sus 5 letras), en coordenadas de d."""
    d.text((x + 10, y + FILA_H // 2), str(i), font=fuente(12, True), fill=CLARO_PERSONA_RGB[persona], anchor="lm")
    d.text((x + 24, y + FILA_H // 2), ORDEN_CORTA[config.ORDENES[i]], font=fuente(11),
           fill=BLANCO_RGB if resaltada else GRIS, anchor="lm")
    for j, letra in enumerate(config.TABLA_LETRAS[i]):
        texto_centrado(d, x + COL0 + j * CELDA + CELDA // 2, y + FILA_H // 2, letra, 16, BLANCO_RGB)


def chuleta(d, capa, x1, persona, dedos, candidato):
    """Tabla del alfabeto: se resalta la fila de la mano izquierda y la letra que se está haciendo."""
    color = COLOR_PERSONA_RGB[persona]
    ancho = COL0 + 5 * CELDA + 16
    alto = 30 + 6 * FILA_H + 10
    x, y = x1 - ancho - 14, 64

    def dibujo(dd):
        dd.rounded_rectangle([0, 0, ancho - 1, alto - 1], 16, fill=PANEL)
        dd.text((10, 16), "izq \\ der", font=fuente(12, True), fill=LILA, anchor="lm")
        for j in range(5):
            texto_centrado(dd, COL0 + j * CELDA + CELDA // 2, 16, str(j + 1), 12, LILA)
        for i in range(len(config.TABLA_LETRAS)):
            fila_chuleta(dd, 0, 30 + i * FILA_H, i, persona)

    capa.alpha_composite(guardada(("chuleta", persona), ancho, alto, dibujo), (x, y))

    # Fila de la mano izquierda y letra (u orden) que se está haciendo
    fila = dedos[0]
    if fila is not None:
        yi = y + 30 + fila * FILA_H
        d.rounded_rectangle([x + 4, yi, x + ancho - 4, yi + FILA_H - 2], 8, fill=con_alfa(color, 200))
        fila_chuleta(d, x, yi, fila, persona, resaltada=True)
    if candidato is not None:
        i, j = candidato
        yi = y + 30 + i * FILA_H
        if j == 0:
            d.rounded_rectangle([x + 21, yi + 1, x + COL0 - 2, yi + FILA_H - 3], 7, outline=BLANCO_RGB, width=2)
        else:
            xc = x + COL0 + (j - 1) * CELDA + CELDA // 2
            d.rounded_rectangle([xc - 12, yi + 1, xc + 12, yi + FILA_H - 3], 7, fill=BLANCO_RGB)
            texto_centrado(d, xc, yi + FILA_H // 2, config.TABLA_LETRAS[i][j - 1], 16, con_alfa(color))


# ------------------------------------------------------------------ todo junto

def dibujar(vista, personas: list, fps: float, t: float):
    """Dibuja la interfaz en la parte de arriba de vista (la de abajo es del chat).
    personas: para cada persona un diccionario con "seguridad", "figura", "manos", "dedos", "gestos"."""
    alto, ancho = vista.shape[:2]
    alto_util = alto - config.ALTO_CHAT
    mitad = ancho // 2

    base = Image.fromarray(cv2.cvtColor(vista[:alto_util], cv2.COLOR_BGR2RGB)).convert("RGBA")
    capa = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)

    # Línea que separa las dos personas
    d.line([(mitad, 60), (mitad, alto_util)], fill=con_alfa(LILA, 150), width=2)

    for i, p in enumerate(personas):
        x0 = i * mitad
        if not p["seguridad"]["desbloqueado"]:
            pantalla_bloqueada(d, capa, x0, mitad, alto_util, i, p["seguridad"], p["figura"], t)
        else:
            color = COLOR_PERSONA_RGB[i]
            izq, der = p["manos"]
            for nombre, mano, n in (("izq", izq, p["dedos"][0]), ("der", der, p["dedos"][1])):
                if mano is not None:
                    recuadro_mano(d, mano["ventana"], color, f"{nombre}  {'?' if n is None else n}")
            for m in p["todas_las_manos"]:              # manos sin pareja todavía
                if m["activa"] and m is not izq and m is not der:
                    x, y, w, h = m["ventana"]
                    d.rounded_rectangle([x, y, x + w, y + h], 18, outline=con_alfa(GRIS, 180), width=2)
            tarjeta_letra(d, x0 + mitad // 2 - 60, i, p["gestos"])
            chuleta(d, capa, x0 + mitad, i, p["dedos"], p["gestos"]["candidato"])
        cabecera(capa, x0, i, p["seguridad"]["desbloqueado"])

    pastilla_fps(d, ancho - 75, fps)                     # arriba a la derecha, como en el boceto

    resultado = Image.alpha_composite(base, capa).convert("RGB")
    vista[:alto_util] = cv2.cvtColor(np.asarray(resultado), cv2.COLOR_RGB2BGR)
