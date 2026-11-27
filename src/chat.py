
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
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import config
import voz

NOMBRE_PERSONA = ["María", "Macarena"]

# Colores en RGB (para PIL). A = rosa, B = morado
ROSA, ROSA_CLARO = (255, 92, 168), (255, 196, 225)
MORADO, LILA = (156, 92, 255), (214, 190, 255)
COLOR_PERSONA_RGB = [ROSA, MORADO]
CLARO_PERSONA_RGB = [ROSA_CLARO, LILA]
FONDO_ARRIBA, FONDO_ABAJO = (52, 18, 66), (28, 10, 44)     # degradado morado oscuro
BLANCO_RGB = (255, 255, 255)
# Los mismos colores en BGR, por si se quieren usar con cv2 (p. ej. en probar_chat.py o main.py)
COLOR_PERSONA = [c[::-1] for c in COLOR_PERSONA_RGB]

# Fuentes: la primera que exista. Las de Windows primero (Segoe UI es la del sistema)
FUENTES_NORMAL = ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
                  "/usr/share/fonts/opentype/inter/Inter-Regular.otf", "DejaVuSans.ttf"]
FUENTES_NEGRITA = ["C:/Windows/Fonts/seguisb.ttf", "C:/Windows/Fonts/segoeuib.ttf",
                   "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf",
                   "DejaVuSans-Bold.ttf"]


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
# OpenCV solo tiene letras muy simples y sin tildes, así que la zona del chat se dibuja
# con PIL (Pillow), que usa las fuentes de Windows: se ven bonitas y con tildes y Ñ.

_fuentes = {}


def _fuente(tamano: int, negrita: bool = False):
    """Carga (una sola vez) la fuente de ese tamaño."""
    clave = (tamano, negrita)
    if clave not in _fuentes:
        for ruta in (FUENTES_NEGRITA if negrita else FUENTES_NORMAL):
            try:
                _fuentes[clave] = ImageFont.truetype(ruta, tamano)
                break
            except OSError:
                continue
        else:
            _fuentes[clave] = ImageFont.load_default(tamano)
    return _fuentes[clave]


def _recortar(texto: str, fuente, ancho_max: int, por_el_final=False) -> str:
    """Recorta el texto para que quepa en ancho_max píxeles (añade '…')."""
    if fuente.getlength(texto) <= ancho_max:
        return texto
    while texto and fuente.getlength("…" + texto) > ancho_max:
        texto = texto[1:] if por_el_final else texto[:-1]
    return "…" + texto if por_el_final else texto + "…"


_degradados = {}


def _degradado(alto: int, ancho: int) -> np.ndarray:
    """Imagen RGB con un degradado vertical de FONDO_ARRIBA a FONDO_ABAJO (se calcula una vez)."""
    if (alto, ancho) not in _degradados:
        f = np.linspace(0, 1, alto)[:, None, None]
        colores = (1 - f) * np.array(FONDO_ARRIBA) + f * np.array(FONDO_ABAJO)
        _degradados[(alto, ancho)] = np.repeat(colores, ancho, axis=1).astype(np.uint8)
    return _degradados[(alto, ancho)]


def _ondas(d, x: int, y_centro: int, color, t: float):
    """Tres barritas que se mueven: indica que ese mensaje se está leyendo en voz alta."""
    for i in range(3):
        h = 6 + 8 * abs(np.sin(t * 8 + i * 1.3))
        d.rounded_rectangle([x + i * 7, y_centro - h / 2, x + i * 7 + 4, y_centro + h / 2], 2, fill=color)


def dibujar(vista, chat: dict, t: float = None):
    """Dibuja la zona del chat en la parte de abajo de la imagen vista (la modifica)."""
    t = time.time() if t is None else t
    alto, ancho = vista.shape[:2]
    alto_zona = config.ALTO_CHAT
    y0 = alto - alto_zona
    mitad = ancho // 2

    # Fondo: degradado morado semitransparente encima del vídeo
    zona = cv2.cvtColor(vista[y0:alto], cv2.COLOR_BGR2RGB)
    zona = cv2.addWeighted(zona, 0.15, _degradado(alto_zona, ancho), 0.85, 0)
    img = Image.fromarray(zona)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, ancho, 2], fill=ROSA)                          # línea rosa arriba

    # Idioma de salida: una "pastilla" arriba a la derecha
    origen = config.IDIOMAS[config.IDIOMA_ESCRITURA][0]
    destino = config.IDIOMAS[chat["idioma"]][0]
    etiqueta = f"Voz: {destino}" if origen == destino else f"{origen} → {destino}"
    f_etiqueta = _fuente(17, negrita=True)
    w = f_etiqueta.getlength(etiqueta)
    d.rounded_rectangle([ancho - w - 40, 12, ancho - 14, 40], 14, fill=MORADO)
    d.text((ancho - w - 27, 26), etiqueta, font=f_etiqueta, fill=BLANCO_RGB, anchor="lm")

    # Historial: burbujas como en WhatsApp. A a la izquierda (rosa), B a la derecha (morado)
    f_texto, f_hora, f_trad = _fuente(19, True), _fuente(14), _fuente(17)
    ancho_max = int(ancho * 0.55)
    y = 12
    for m in chat["mensajes"][-config.MENSAJES_VISIBLES:]:
        p = m["persona"]
        hora = m["hora"]
        texto = m["texto"]
        trad = ""
        if m["idioma"] != config.IDIOMA_ESCRITURA:
            trad = m["traduccion"] if m["traduccion"] is not None else "traduciendo…"
            trad = f"  ·  {config.IDIOMAS[m['idioma']][0]}: {trad}"
        texto = _recortar(texto, f_texto, ancho_max - 70)
        trad = _recortar(trad, f_trad, ancho_max - 70 - f_texto.getlength(texto))
        w = 58 + f_texto.getlength(texto) + f_trad.getlength(trad) + 16
        x = 16 if p == 0 else ancho - 16 - w
        if p == 1 and y < 44:            # que no tape la pastilla del idioma
            x -= 150
        d.rounded_rectangle([x, y, x + w, y + 38], 16, fill=COLOR_PERSONA_RGB[p])
        d.text((x + 14, y + 20), hora, font=f_hora, fill=CLARO_PERSONA_RGB[p], anchor="lm")
        xt = x + 58
        d.text((xt, y + 19), texto, font=f_texto, fill=BLANCO_RGB, anchor="lm")
        xt += f_texto.getlength(texto)
        d.text((xt, y + 20), trad, font=f_trad, fill=CLARO_PERSONA_RGB[p], anchor="lm")
        if m["estado"] == "hablando":
            xo = x + w + 10 if p == 0 else x - 30
            _ondas(d, xo, y + 19, COLOR_PERSONA_RGB[p], t)
        y += 46

    # Frase que está escribiendo cada persona, en su mitad, con un cursor que parpadea
    f_borrador, f_letra = _fuente(26, True), _fuente(20, True)
    yb = alto_zona - 62
    for p, x0 in enumerate([0, mitad]):
        color = COLOR_PERSONA_RGB[p]
        d.rounded_rectangle([x0 + 12, yb, x0 + mitad - 12, yb + 50], 25,
                            fill=(40, 14, 56), outline=color, width=3)
        d.ellipse([x0 + 20, yb + 7, x0 + 56, yb + 43], fill=color)       # circulito con la letra
        d.text((x0 + 38, yb + 25), "AB"[p], font=f_letra, fill=BLANCO_RGB, anchor="mm")   # A o B, como arriba
        texto = _recortar(chat["borradores"][p], f_borrador, mitad - 110, por_el_final=True)
        if not texto:
            d.text((x0 + 70, yb + 25), "Escribe con las manos…", font=_fuente(20), fill=(150, 120, 170),
                   anchor="lm")
        d.text((x0 + 70, yb + 25), texto, font=f_borrador, fill=BLANCO_RGB, anchor="lm")
        if int(t * 2) % 2 == 0:                                            # cursor
            xc = x0 + 72 + f_borrador.getlength(texto)
            d.rounded_rectangle([xc, yb + 12, xc + 3, yb + 38], 1, fill=color)

    vista[y0:alto] = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR)