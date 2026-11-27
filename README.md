# SignaVoz

Proyecto final de **Visión por Ordenador I** (iMAT, ICAI · Universidad Pontificia Comillas, curso 2026/27).

**Autoras:** María de Yarza Lacarra y Macarena Gelado Martín.

SignaVoz permite que dos personas sentadas una al lado de la otra se comuniquen usando solo las manos. Cada letra se forma con el número de dedos levantados en cada mano (la mano izquierda elige la fila y la derecha la letra). La cámara reconoce las letras, las escribe en un chat en pantalla y el ordenador las lee en voz alta.

## Estructura

```
SignaVoz/
├── src/
│   ├── config.py            # parámetros (cámara, tablero, tarjetas, guantes, alfabeto...)
│   ├── capturar_fotos.py    # fotos del tablero para calibrar
│   ├── calibracion.py       # calibración offline -> data/calibracion.npz
│   ├── tarjetas.py          # genera las tarjetas del sistema de seguridad
│   ├── patrones.py          # detector de patrones (qué tarjeta se enseña)
│   ├── probar_patrones.py   # prueba en vivo del detector, con los pasos intermedios
│   ├── seguridad.py         # decodificador de la secuencia de tarjetas
│   ├── chat.py              # chat compartido (zona de abajo de la pantalla)
│   ├── voz.py               # lectura en voz alta con pyttsx3 (una voz por persona)
│   ├── traduccion.py        # traducción del mensaje al idioma de salida
│   ├── probar_chat.py       # prueba del chat y la voz con el teclado (sin cámara)
│   ├── ajustar_guante.py    # elegir el color de los guantes (barras HSV)
│   ├── manos.py             # detección y seguimiento de las manos (meanShift + Kalman)
│   ├── dedos.py             # conteo de dedos de cada mano (morfología + floodFill)
│   ├── alfabeto.py          # de los dedos a letras y órdenes del chat
│   ├── probar_manos.py      # prueba en vivo de manos y dedos, con los pasos intermedios
│   ├── interfaz.py          # lo que se dibuja encima del vídeo (menos el chat)
│   └── main.py              # programa principal
├── data/
│   ├── calibracion/         # fotos del tablero
│   └── tarjetas/            # tarjetas para imprimir (hoja_A4.png)
├── requirements.txt
└── README.md
```

## Instalación

```bash
pip install -r requirements.txt
```

## Uso

Todos los comandos se ejecutan desde la carpeta raíz del proyecto.

1. Hacer fotos del tablero (tecla `f` para guardar): `python src/capturar_fotos.py`
2. Calibrar la cámara: `python src/calibracion.py`
3. Generar las tarjetas: `python src/tarjetas.py` e imprimir `data/tarjetas/hoja_A4.png` al 100 %
4. Probar el detector de tarjetas: `python src/probar_patrones.py` (`g` guarda los pasos, `q` sale)
5. Probar el chat y la voz con el teclado: `python src/probar_chat.py`
   (TAB cambia de persona, ENTER envía y lo lee en voz alta, `0` cambia el idioma, ESC sale).
   Para ver qué voces hay instaladas: `python src/voz.py`
6. Con los guantes puestos, ajustar su color: `python src/ajustar_guante.py` (`p` escribe los valores para `config.py`)
7. Probar las manos y los dedos: `python src/probar_manos.py` (`g` guarda los pasos, `q` sale)
8. Ejecutar el sistema: `python src/main.py`
   (`r` vuelve a bloquear, `i` cambia el idioma, `m` enseña la máscara de los guantes, `q` sale)

Las imágenes que guardan los programas de prueba (`g`) van a `results/`, para las figuras del informe.

### Guantes

Las manos se detectan por el color de unos guantes negros. Para que funcione bien:
ropa clara, el pelo recogido o tapado y las manos delante de la pared (todo lo oscuro se parece al guante).
Si se cambia de sitio o de luz, conviene reajustar el color con `ajustar_guante.py`.

### Alfabeto

La mano izquierda (0-5 dedos) elige la fila y la derecha (1-5 dedos) la letra.
Con la derecha cerrada, la izquierda da órdenes. Entre gesto y gesto hay que cerrar las dos manos.

| izq \ der | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| 0 | A | B | C | D | E |
| 1 | F | G | H | I | J |
| 2 | K | L | M | N | Ñ |
| 3 | O | P | Q | R | S |
| 4 | T | U | V | W | X |
| 5 | Y | Z | , | . | ? |

Órdenes (derecha cerrada): izquierda 1 = espacio, 2 = borrar letra, 3 = enviar y leer en voz alta,
4 = borrar palabra, 5 = bloquear.

### Chat, voz e idiomas

El chat se usa desde el programa principal con funciones sencillas de `src/chat.py`:
`anadir_letra`, `espacio`, `borrar`, `enviar`, `cambiar_idioma` y `dibujar` (detalles al principio del archivo).
Al enviar, la frase se lee en voz alta en otro hilo (el vídeo no se congela). Si el idioma de salida
no es el español, antes se traduce (necesita internet; sin internet se lee el texto original).
Para que cada idioma suene bien hay que tener su voz instalada en Windows
(Configuración → Hora e idioma → Voz → Agregar voces).

Las contraseñas de cada persona están en `src/config.py` (`CONTRASENA_A` y `CONTRASENA_B`).

## Estado

- [x] Lectura de vídeo y FPS en pantalla
- [x] Calibración de la cámara
- [x] Sistema de seguridad: detección de patrones
- [x] Sistema de seguridad: decodificador de secuencia
- [x] Detección de manos (guantes negros) y tracker (meanShift + Kalman)
- [x] Conteo de dedos y alfabeto
- [x] Chat compartido y voz, una por persona
- [x] Interfaz
- [x] Ampliación: dos personas a la vez
- [x] Ampliación: traducción a otro idioma
- [ ] Ampliación: frases rápidas con pictogramas
