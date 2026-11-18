# Prueba del chat y la voz SIN cámara: se escribe con el teclado como si fueran gestos.
#   letras y números -> se añaden a la frase de la persona activa
#   TAB              -> cambia de persona (A <-> B)
#   ESPACIO          -> espacio
#   BORRAR (<-)      -> borra la última letra
#   ENTER            -> envía la frase: se lee en voz alta (traducida si toca)
#   0                -> cambia el idioma de salida (ESP -> ENG -> FRA -> ...)
#   ESC              -> salir
# Con "--sin-voz" no se lee nada (por ejemplo, si el ordenador no tiene altavoces):
#   python src/probar_chat.py --sin-voz

import sys
import time
import cv2
import numpy as np
import config
import chat

mi_chat = chat.nuevo_chat(con_voz="--sin-voz" not in sys.argv)
persona = 0

AYUDA = ["Escribe con el teclado (la ventana tiene que estar seleccionada)",
         "TAB: cambiar de persona   ESPACIO: espacio   BORRAR: borrar letra",
         "ENTER: enviar y leer en voz alta   0: cambiar idioma   ESC: salir"]

while True:
    # Fondo gris en lugar de la cámara, con la ayuda de las teclas
    vista = np.full((config.ALTO, config.ANCHO, 3), 90, np.uint8)
    for i, linea in enumerate(AYUDA):
        cv2.putText(vista, linea, (40, 60 + 40 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    x0 = 0 if persona == 0 else config.ANCHO // 2
    cv2.putText(vista, f"Escribe la persona {chat.NOMBRE_PERSONA[persona]}", (x0 + 40, 260),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, chat.COLOR_PERSONA[persona], 3)

    chat.dibujar(vista, mi_chat, time.time())
    cv2.imshow("SignaVoz - prueba del chat", vista)

    tecla = cv2.waitKey(30) & 0xFF
    if tecla == 27:                       # ESC
        break
    elif tecla == 9:                      # TAB
        persona = 1 - persona
    elif tecla == 32:                     # ESPACIO
        chat.espacio(mi_chat, persona)
    elif tecla == 8:                      # BORRAR
        chat.borrar(mi_chat, persona)
    elif tecla in (13, 10):               # ENTER
        chat.enviar(mi_chat, persona)
    elif tecla == ord('0'):
        chat.cambiar_idioma(mi_chat)
    elif tecla in (209, 241):             # Ñ / ñ
        chat.anadir_letra(mi_chat, persona, "Ñ")
    elif tecla < 128 and chr(tecla).isalnum():   # letras y números (255 = ninguna tecla)
        chat.anadir_letra(mi_chat, persona, chr(tecla))

chat.cerrar(mi_chat)
cv2.destroyAllWindows()
