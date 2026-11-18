# Chat compartido de SignaVoz: la zona de abajo de la pantalla.
#
# Cada persona (0 = A, izquierda; 1 = B, derecha) va escribiendo su frase letra a letra
# en su mitad. Al enviarla, pasa al historial (compartido, arriba de la zona del chat)
# y se lee en voz alta con su voz, traducida al idioma de salida si se ha elegido otro.
#
# Cómo se usa desde el programa principal:
#
#     import chat
#     mi_chat = chat.nuevo_chat()             # una vez, al empezar
#     chat.anadir_letra(mi_chat, 0, "H")      # la persona A ha hecho la letra H
#     chat.espacio(mi_chat, 0)
#     chat.borrar(mi_chat, 0)                 # borra la última letra de A
#     chat.enviar(mi_chat, 0)                 # A envía su frase: se lee en voz alta
#     chat.cambiar_idioma(mi_chat)            # ESP -> ENG -> FRA -> ...
#     chat.dibujar(vista, mi_chat)            # en cada frame, antes de cv2.imshow
#     chat.cerrar(mi_chat)                    # al salir
#
# Para probarlo sin cámara, con el teclado: python src/probar_chat.py

import time
import unicodedata
import cv2
import numpy as np
import config
import voz

COLOR_PERSONA = [(0, 165, 255), (255, 150, 50)]   # A naranja, B azul (igual que en main.py)
NOMBRE_PERSONA = ["A", "B"]
BLANCO, GRIS, FONDO = (255, 255, 255), (170, 170, 170), (30, 30, 30)
FUENTE = cv2.FONT_HERSHEY_SIMPLEX


def nuevo_chat(con_voz: bool = True) -> dict:
    """Chat vacío. Con con_voz=False no se lee nada en voz alta (útil para pruebas)."""
    return {
        "borradores": ["", ""],         # lo que está escribiendo cada persona
        "mensajes": [],                 # enviados: {"persona", "texto", "idioma", "traduccion", "estado"}
        "idioma": config.IDIOMA_ESCRITURA,   # idioma en el que se lee (y se traduce)
        "cola_voz": voz.iniciar() if con_voz else None,
    }


# ---------------------------------------------------------------- acciones

def anadir_letra(chat: dict, persona: int, letra: str):
    """Añade una letra (o cualquier carácter) a la frase de la persona."""
    chat["borradores"][persona] += letra.upper()


def espacio(chat: dict, persona: int):
    """Añade un espacio (no deja poner dos seguidos ni empezar con espacio)."""
    texto = chat["borradores"][persona]
    if texto and not texto.endswith(" "):
        chat["borradores"][persona] = texto + " "


def borrar(chat: dict, persona: int):
    """Borra la última letra de la frase de la persona."""
    chat["borradores"][persona] = chat["borradores"][persona][:-1]


def enviar(chat: dict, persona: int):
    """Envía la frase de la persona al historial y la lee en voz alta.
    Devuelve el mensaje (diccionario) o None si no había nada escrito."""
    texto = chat["borradores"][persona].strip()
    if not texto:
        return None
    mensaje = {"persona": persona, "texto": texto, "idioma": chat["idioma"],
               "traduccion": None, "estado": "", "hora": time.strftime("%H:%M")}
    chat["mensajes"].append(mensaje)
    chat["borradores"][persona] = ""
    if chat["cola_voz"] is not None:
        voz.leer(chat["cola_voz"], mensaje)     # traduce y habla en otro hilo
    elif chat["idioma"] == config.IDIOMA_ESCRITURA:
        mensaje["traduccion"] = texto
    return mensaje


def cambiar_idioma(chat: dict, idioma: str = None):
    """Cambia el idioma de salida. Sin idioma, pasa al siguiente de config.IDIOMAS."""
    if idioma is None:
        lista = list(config.IDIOMAS)
        idioma = lista[(lista.index(chat["idioma"]) + 1) % len(lista)]
    chat["idioma"] = idioma


def cerrar(chat: dict):
    """Para el hilo de la voz."""
    if chat["cola_voz"] is not None:
        voz.parar(chat["cola_voz"])


# ---------------------------------------------------------------- dibujo

def _ascii(texto: str) -> str:
    """cv2.putText solo sabe pintar letras sin tilde: Á -> A, Ñ -> N~ ..."""
    texto = texto.replace("Ñ", "N~").replace("ñ", "n~")
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()


def _recortar(texto: str, ancho_max: int, escala: float, grosor: int, por_el_final=False) -> str:
    """Recorta el texto para que quepa en ancho_max píxeles (añade '...')."""
    if cv2.getTextSize(texto, FUENTE, escala, grosor)[0][0] <= ancho_max:
        return texto
    while texto and cv2.getTextSize("..." + texto, FUENTE, escala, grosor)[0][0] > ancho_max:
        texto = texto[1:] if por_el_final else texto[:-1]
    return "..." + texto if por_el_final else texto + "..."


def dibujar(vista, chat: dict, t: float = None):
    """Dibuja la zona del chat en la parte de abajo de la imagen vista (la modifica)."""
    t = time.time() if t is None else t
    alto, ancho = vista.shape[:2]
    y0 = alto - config.ALTO_CHAT
    mitad = ancho // 2

    # Fondo oscuro semitransparente para que el texto se lea encima del vídeo
    zona = vista[y0:alto]
    zona[:] = cv2.addWeighted(zona, 0.25, np.full_like(zona, FONDO), 0.75, 0)
    cv2.line(vista, (0, y0), (ancho, y0), BLANCO, 2)

    # Idioma de salida, arriba a la derecha de la zona
    origen = config.IDIOMAS[config.IDIOMA_ESCRITURA][0]
    destino = config.IDIOMAS[chat["idioma"]][0]
    etiqueta = f"Voz: {destino}" if origen == destino else f"Traducir: {origen} -> {destino}"
    (w, _), _ = cv2.getTextSize(etiqueta, FUENTE, 0.6, 2)
    cv2.putText(vista, etiqueta, (ancho - w - 15, y0 + 25), FUENTE, 0.6, (0, 255, 255), 2)

    # Historial: los últimos mensajes enviados (el más reciente abajo)
    y = y0 + 30
    for m in chat["mensajes"][-config.MENSAJES_VISIBLES:]:
        color = COLOR_PERSONA[m["persona"]]
        cabecera = f"{m['hora']} {NOMBRE_PERSONA[m['persona']]}: "
        cv2.putText(vista, cabecera, (15, y), FUENTE, 0.6, color, 2)
        x = 15 + cv2.getTextSize(cabecera, FUENTE, 0.6, 2)[0][0]
        texto = m["texto"]
        if m["idioma"] != config.IDIOMA_ESCRITURA:
            traduccion = m["traduccion"] if m["traduccion"] is not None else "traduciendo..."
            texto += f"  ->  [{config.IDIOMAS[m['idioma']][0]}] {traduccion}"
        if m["estado"] == "hablando":
            texto += "   (hablando)"
        cv2.putText(vista, _recortar(_ascii(texto), ancho - x - 200, 0.6, 1), (x, y), FUENTE, 0.6, BLANCO, 1)
        y += 30

    # Frase que está escribiendo cada persona, en su mitad, con un cursor que parpadea
    cursor = "_" if int(t * 2) % 2 == 0 else " "
    y_borrador = alto - 25
    cv2.line(vista, (mitad, y_borrador - 45), (mitad, alto), BLANCO, 1)
    for persona, x0 in enumerate([0, mitad]):
        color = COLOR_PERSONA[persona]
        cv2.rectangle(vista, (x0 + 8, y_borrador - 40), (x0 + mitad - 8, y_borrador + 15), color, 2)
        cv2.putText(vista, NOMBRE_PERSONA[persona] + ">", (x0 + 18, y_borrador), FUENTE, 0.9, color, 2)
        texto = _recortar(_ascii(chat["borradores"][persona]) + cursor, mitad - 90, 0.9, 2, por_el_final=True)
        cv2.putText(vista, texto, (x0 + 60, y_borrador), FUENTE, 0.9, BLANCO, 2)
