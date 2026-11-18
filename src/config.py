# Parámetros comunes del proyecto

# Cámara
CAMARA = 0          # si la webcam no se abre, prueba con 1
ANCHO = 1280
ALTO = 720

# Tablero de ajedrez: número de esquinas INTERIORES (no de casillas)
# Un tablero de 10 x 7 casillas tiene 9 x 6 esquinas interiores
TABLERO = (9, 6)
LADO_CASILLA_MM = 25  # mide una casilla del tablero impreso con una regla

# Rutas
CARPETA_FOTOS = "data/calibracion"
ARCHIVO_CALIBRACION = "data/calibracion.npz"
CARPETA_TARJETAS = "data/tarjetas"
CARPETA_RESULTADOS = "results"

# Sistema de seguridad: tarjetas
FIGURAS = ["circulo", "corazon", "estrella", "rayas"]
LADO_ZONA = 240      # lado (px) del recuadro donde se enseña la tarjeta
# Parámetros del detector (ajustados con src/probar_patrones.py)
UMBRAL_PAPEL = 120           # gris por encima -> papel blanco (bájalo si hay poca luz)
MIN_PAPEL = 0.30             # fracción mínima del recuadro que debe ser papel blanco
MIN_FIGURA = 0.05            # fracción mínima del recuadro que debe ocupar la figura negra
CANNY_BAJO = 50
CANNY_ALTO = 150
HOUGH_VOTOS = 40
HOUGH_LONGITUD_MIN = 0.30    # longitud mínima de una recta, en fracción del lado de la zona
HOUGH_HUECO_MAX = 10
TOLERANCIA_ANGULO = 15       # grados: diferencia máxima para considerar dos rectas paralelas
UMBRAL_HARRIS = 5e6          # respuesta mínima de Harris para que la figura tenga esquinas
                             # (medido: círculo < 1,2e6; figuras con esquinas > 1,5e7)

# Sistema de seguridad: decodificador de la secuencia
CONTRASENA_A = ["corazon", "estrella", "circulo", "rayas"]   # persona A (izquierda)
CONTRASENA_B = ["rayas", "circulo", "corazon", "estrella"]   # persona B (derecha)
FRAMES_CONFIRMAR = 8     # frames seguidos viendo la misma figura para que cuente (~0,3 s)
FRAMES_RETIRAR = 5       # frames sin tarjeta para dar por retirada la anterior
TIEMPO_OLVIDO = 10       # segundos sin enseñar nada para olvidar lo que se llevaba
TIEMPO_MENSAJE = 2       # segundos que se ve el aviso de "INCORRECTO"

# Chat y voz
ALTO_CHAT = 230          # alto (px) de la zona del chat, abajo de la pantalla
MENSAJES_VISIBLES = 3    # cuántos mensajes enviados se ven en el historial
IDIOMA_ESCRITURA = "es"  # idioma en el que se escribe con las manos
# Idiomas de salida (se pasa de uno a otro con cambiar_idioma). Para cada uno:
# nombre en pantalla y palabras que aparecen en el nombre de las voces de ese idioma
# (en Windows se llaman p. ej. "Microsoft Helena Desktop - Spanish (Spain)")
IDIOMAS = {
    "es": ("ESP", ["spanish", "espa"]),
    "en": ("ENG", ["english", "ingl"]),
    "fr": ("FRA", ["french", "franc"]),
    "it": ("ITA", ["italian", "itali"]),
    "de": ("DEU", ["german", "alem"]),
}
VELOCIDAD_VOZ = [170, 150]   # palabras por minuto de la persona A y B (también las distingue)
