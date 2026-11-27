# Del número de dedos de cada mano a letras y órdenes del chat.
#
# La mano izquierda (0-5 dedos) elige la fila de config.TABLA_LETRAS y la derecha
# (1-5 dedos) la letra de esa fila. Con la derecha cerrada (0 dedos), los dedos de la
# izquierda son una orden (config.ORDENES): 0 reposo, 1 espacio, 2 borrar, 3 enviar,
# 4 borrar palabra, 5 bloquear.
#
# Igual que con las tarjetas del sistema de seguridad, para que un gesto cuente:
#   - hay que mantenerlo FRAMES_GESTO frames seguidos (un fallo suelto del conteo no escribe nada)
#   - antes del siguiente hay que volver a reposo (las dos manos cerradas) FRAMES_REPOSO frames.
#     Así una letra no se escribe muchas veces y se pueden escribir letras dobles (LL, RR).
#
# Cada persona tiene su "estado de gestos" (un diccionario).

import config
import chat


def gesto_a_accion(izquierda: int, derecha: int):
    """Traduce un gesto (dedos de cada mano) a ("letra", "H") o ("orden", "enviar")."""
    if derecha == 0:
        return ("orden", config.ORDENES[izquierda])
    return ("letra", config.TABLA_LETRAS[izquierda][derecha - 1])


def nuevo_estado() -> dict:
    return {"candidato": None, "frames": 0, "frames_distinto": 0,
            "esperando_reposo": False, "frames_reposo": 0}


def actualizar(estado: dict, izquierda, derecha):
    """izquierda, derecha: dedos de cada mano en este frame (None si no se ve la mano).
    Devuelve la acción si en este frame se completa un gesto, o None.
    Un frame suelto mal contado no estropea el gesto: solo se cambia de gesto si el
    nuevo se ve más de TOLERANCIA_FRAMES frames seguidos."""
    if izquierda is None or derecha is None:
        estado["candidato"], estado["frames"] = None, 0
        return None

    gesto = (int(izquierda), int(derecha))

    # Reposo: las dos manos cerradas
    if gesto == (0, 0):
        estado["frames_reposo"] += 1
        if estado["frames_reposo"] >= config.FRAMES_REPOSO:
            estado["esperando_reposo"] = False
            estado["candidato"], estado["frames"] = None, 0
        return None

    if estado["esperando_reposo"]:
        estado["frames_reposo"] = 0
        return None

    if gesto == estado["candidato"]:
        estado["frames"] += 1
        estado["frames_distinto"] = 0
        estado["frames_reposo"] = 0
    else:
        estado["frames_distinto"] += 1
        if estado["candidato"] is None or estado["frames_distinto"] > config.TOLERANCIA_FRAMES:
            estado["candidato"], estado["frames"], estado["frames_distinto"] = gesto, 1, 0
            estado["frames_reposo"] = 0

    if estado["frames"] >= config.FRAMES_GESTO:
        estado["esperando_reposo"] = True
        estado["candidato"], estado["frames"] = None, 0
        return gesto_a_accion(*gesto)
    return None


def aplicar(accion, mi_chat: dict, persona: int) -> bool:
    """Aplica la acción al chat de María. Devuelve True si la persona pide bloquear."""
    tipo, valor = accion
    if tipo == "letra":
        chat.anadir_letra(mi_chat, persona, valor)
    elif valor == "espacio":
        chat.espacio(mi_chat, persona)
    elif valor == "borrar":
        chat.borrar(mi_chat, persona)
    elif valor == "enviar":
        chat.enviar(mi_chat, persona)
    elif valor == "borrar palabra":
        texto = mi_chat["borradores"][persona].rstrip()
        mi_chat["borradores"][persona] = texto[:texto.rfind(" ") + 1] if " " in texto else ""
    elif valor == "bloquear":
        return True
    return False


def progreso(estado: dict) -> float:
    """De 0 a 1: cuánto falta para que cuente el gesto que se está haciendo (para dibujarlo)."""
    return min(estado["frames"] / config.FRAMES_GESTO, 1.0)
