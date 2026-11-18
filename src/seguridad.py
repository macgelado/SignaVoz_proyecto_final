# Decodificador de la secuencia del sistema de seguridad.
# Cada persona tiene su propio "estado" (un diccionario). En cada frame se llama a
# actualizar() con la figura que ha visto el detector (o None), y se van guardando las
# tarjetas enseñadas, hasta 4. Con 4 se compara con la contraseña: si coincide se
# desbloquea y si no, se avisa y se empieza de nuevo.
#
# Para que una tarjeta cuente:
#   - se tiene que ver la misma figura FRAMES_CONFIRMAR frames seguidos
#     (así un fallo suelto del detector no mete una tarjeta equivocada)
#   - antes de la siguiente hay que retirar la tarjeta (FRAMES_RETIRAR frames sin nada).
#     Así una tarjeta que se queda delante no cuenta varias veces y se puede
#     repetir una figura en la contraseña.
# La secuencia se olvida si pasan TIEMPO_OLVIDO segundos sin enseñar nada, o con reset().

import config


def nuevo_estado(contrasena: list) -> dict:
    """Estado inicial de una persona: bloqueada y sin ninguna tarjeta enseñada."""
    return {
        "contrasena": contrasena,
        "secuencia": [],             # tarjetas enseñadas hasta ahora
        "desbloqueado": False,
        "candidata": None,           # figura que se está viendo ahora
        "frames_candidata": 0,       # cuántos frames seguidos se lleva viendo
        "frames_sin_tarjeta": 0,
        "esperando_retirar": False,  # True después de meter una tarjeta, hasta que se retira
        "t_ultima": 0.0,             # cuándo se metió la última tarjeta (s)
        "t_incorrecto": -100.0,      # cuándo se falló la contraseña (s)
    }


def reset(estado: dict) -> dict:
    """Olvida la secuencia y vuelve a bloquear."""
    return nuevo_estado(estado["contrasena"])


def actualizar(estado: dict, figura, t: float):
    """figura: lo que dice el detector en este frame (o None). t: tiempo en segundos."""
    if estado["desbloqueado"]:
        return

    # No se ve ninguna tarjeta
    if figura is None:
        estado["frames_sin_tarjeta"] += 1
        estado["candidata"], estado["frames_candidata"] = None, 0
        if estado["frames_sin_tarjeta"] >= config.FRAMES_RETIRAR:
            estado["esperando_retirar"] = False
        if estado["secuencia"] and t - estado["t_ultima"] > config.TIEMPO_OLVIDO:
            estado["secuencia"] = []
        return

    # Se ve una tarjeta
    estado["frames_sin_tarjeta"] = 0
    if estado["esperando_retirar"]:
        return
    if figura == estado["candidata"]:
        estado["frames_candidata"] += 1
    else:
        estado["candidata"], estado["frames_candidata"] = figura, 1

    # Se ha visto suficientes frames seguidos: cuenta
    if estado["frames_candidata"] >= config.FRAMES_CONFIRMAR:
        estado["secuencia"].append(figura)
        estado["t_ultima"] = t
        estado["esperando_retirar"] = True
        estado["candidata"], estado["frames_candidata"] = None, 0

        # Con 4 tarjetas se comprueba la contraseña
        if len(estado["secuencia"]) == len(estado["contrasena"]):
            if estado["secuencia"] == estado["contrasena"]:
                estado["desbloqueado"] = True
            else:
                estado["t_incorrecto"] = t
                estado["secuencia"] = []


def mostrando_incorrecto(estado: dict, t: float) -> bool:
    """True durante TIEMPO_MENSAJE segundos después de fallar la contraseña."""
    return t - estado["t_incorrecto"] < config.TIEMPO_MENSAJE
