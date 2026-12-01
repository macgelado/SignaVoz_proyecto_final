# Traducción del texto del chat a otro idioma.
# Necesita internet. Prueba varios traductores, del mejor al peor:
#   1) Google, por su dirección "translate.googleapis.com" (la que suele funcionar)
#   2) Google a través de deep-translator (a veces dice "too many requests")
#   3) MyMemory (funciona casi siempre, pero traduce peor)
# Si no funciona ninguno devuelve el texto sin traducir, para que el programa no se
# pare nunca por esto.

import requests

try:
    from deep_translator import GoogleTranslator, MyMemoryTranslator
except ImportError:
    GoogleTranslator = MyMemoryTranslator = None

# MyMemory quiere el idioma con país
CODIGOS_MYMEMORY = {"es": "es-ES", "en": "en-GB", "fr": "fr-FR", "it": "it-IT", "de": "de-DE"}


def _google_api(texto: str, origen: str, destino: str) -> str:
    """Traduce con la dirección pública de Google Translate (sin clave)."""
    respuesta = requests.get("https://translate.googleapis.com/translate_a/single",
                             params={"client": "gtx", "sl": origen, "tl": destino, "dt": "t", "q": texto},
                             timeout=3)   # si no contesta en 3 s, se prueba otra forma
    respuesta.raise_for_status()
    return "".join(trozo[0] for trozo in respuesta.json()[0])


def traducir(texto: str, origen: str, destino: str) -> str:
    """Traduce texto del idioma origen al destino ("es", "en", ...).
    Si no se puede traducir, devuelve el mismo texto."""
    if origen == destino or not texto.strip():
        return texto
    if GoogleTranslator is None:
        print("[traduccion] Falta deep-translator: pip install deep-translator")
        return texto
    texto_min = texto.lower()   # en minúsculas se traduce mejor (con las manos se escribe en mayúsculas)
    try:
        return _google_api(texto_min, origen, destino)
    except Exception as error:
        print(f"[traduccion] translate.googleapis.com no ha podido ({error}). Se prueba otra forma.")
    try:
        return GoogleTranslator(source=origen, target=destino).translate(texto_min)
    except Exception as error:
        print(f"[traduccion] Google no ha podido ({type(error).__name__}). Se prueba con MyMemory.")
    try:
        return MyMemoryTranslator(source=CODIGOS_MYMEMORY.get(origen, origen),
                                  target=CODIGOS_MYMEMORY.get(destino, destino)).translate(texto_min)
    except Exception as error:
        print(f"[traduccion] No se pudo traducir ({error}). Se usa el texto original.")
        return texto


if __name__ == "__main__":
    # Prueba rápida: python src/traduccion.py
    for frase in ["HOLA QUE TAL ESTAS", "SOY LA MEJOR", "TENGO VEINTIUN AÑOS"]:
        print(frase, "->", traducir(frase, "es", "en"))