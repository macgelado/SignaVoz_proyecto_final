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

# Detección de manos: color de los guantes en HSV (ajustar con src/ajustar_guante.py)
# Se usan guantes de un color que no aparece en la escena (como el coche verde del lab 5).
# Guantes NEGROS: lo que los define es el brillo (V) bajo; el tono y la saturación dan igual.
# Medido con la cámara: brillo del guante V mediana 40, del pelo castaño 67, de la ropa oscura 32.
# Con V <= 60 las manos salen enteras y el pelo apenas se cuela; la ropa oscura sí, así que
# hace falta ropa clara (y el pelo recogido o tapado) y las manos delante de la pared.
# (Con los guantes naranjas de antes eran (0, 45, 190) - (22, 255, 255): se confundían con la piel.)
GUANTE_MIN = (0, 0, 0)       # (H, S, V) mínimos
GUANTE_MAX = (179, 255, 60)  # (H, S, V) máximos
# Canal con el que el seguimiento (meanShift, lab 5) hace el histograma del guante:
# 0 = tono (para guantes de color), 2 = brillo (para guantes negros, que no tienen tono)
CANAL_SEGUIMIENTO = 2
MIN_PIXELES_MANO = 4000      # píxeles de guante mínimos para considerar que hay una mano
                             # (medido con guantes negros: mano abierta ~30.000, puño ~14.000 pero a
                             # veces baja a ~4.400; con 6.000 se perdían algunos puños)
MIN_LADO_MANO = 40           # ancho y alto mínimos (px) de una mano (descarta rayas y mechones de pelo)
MIN_RELLENO_MANO = 0.25      # fracción mínima de su recuadro que ocupa una mano (una raya diagonal ocupa muy poco)
FRAMES_PERDIDA = 10          # frames sin ver la mano antes de dejar de seguirla

# Conteo de dedos
# Ajustados con un vídeo de los gestos con guantes negros (1274 frames): con los valores de
# antes (0.35, 0.02, 0.30, pensados para los guantes naranjas) los nudillos del puño contaban
# como un dedo; exigiendo que un dedo sea más largo, el puño pasa del 87 % al 91 % de aciertos.
FRACCION_PALMA = 0.30        # tamaño del kernel de la apertura que borra los dedos (fracción de la mano)
MIN_AREA_DEDO = 0.03         # una mancha es dedo si su área es al menos esto por el área de la palma...
MIN_LARGO_DEDO = 0.55        # ...y su largo al menos esto por el radio de la palma

# Alfabeto: la mano izquierda (0-5 dedos) elige la fila y la derecha (1-5) la letra.
# Con la derecha cerrada (0 dedos) son órdenes, según los dedos de la izquierda.
TABLA_LETRAS = ["ABCDE",     # izquierda 0
                "FGHIJ",     # izquierda 1
                "KLMNÑ",     # izquierda 2
                "OPQRS",     # izquierda 3
                "TUVWX",     # izquierda 4
                "YZ,.?"]     # izquierda 5   (la tabla de la propuesta y de la lámina)
ORDENES = {0: "reposo", 1: "espacio", 2: "borrar", 3: "enviar", 4: "borrar palabra", 5: "bloquear"}
FRAMES_GESTO = 20            # frames seguidos con el mismo gesto para que cuente (~0,7 s). Con 12 (0,4 s),
                             # al levantar los dedos uno a uno se colaban letras intermedias
FRAMES_REPOSO = 5            # frames en reposo (las dos manos cerradas) antes del siguiente gesto
TOLERANCIA_FRAMES = 3        # frames seguidos con otro gesto que se perdonan (fallos sueltos del conteo)
