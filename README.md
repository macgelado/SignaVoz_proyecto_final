# SignaVoz

Proyecto final de **Visión por Ordenador I** (iMAT, ICAI · Universidad Pontificia Comillas, curso 2026/27).

**Autoras:** María de Yarza Lacarra y Macarena Gelado Martín.

SignaVoz permite que dos personas sentadas una al lado de la otra se comuniquen usando solo las manos. Cada letra se forma con el número de dedos levantados en cada mano (la mano izquierda elige la fila y la derecha la letra). La cámara reconoce las letras, las escribe en un chat en pantalla y el ordenador las lee en voz alta.

## Estructura

```
SignaVoz/
├── src/
│   ├── config.py            # parámetros (cámara, tablero, rutas)
│   ├── test.py              # prueba de la cámara (material de la asignatura)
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

1. Comprobar la cámara: `python src/test.py`
2. Hacer fotos del tablero (tecla `f` para guardar): `python src/capturar_fotos.py`
3. Calibrar la cámara: `python src/calibracion.py`
4. Generar las tarjetas: `python src/tarjetas.py` e imprimir `data/tarjetas/hoja_A4.png` al 100 %
5. Probar el detector de tarjetas: `python src/probar_patrones.py` (`g` guarda los pasos, `q` sale)
6. Probar el chat y la voz con el teclado: `python src/probar_chat.py`
   (TAB cambia de persona, ENTER envía y lo lee en voz alta, `0` cambia el idioma, ESC sale).
   Para ver qué voces hay instaladas: `python src/voz.py`
7. Ejecutar el sistema: `python src/main.py` (`r` vuelve a bloquear, `q` sale)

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
- [x] Sistema de seguridad: detección de patrones (probado en simulación; falta con cámara)
- [x] Sistema de seguridad: decodificador de secuencia
- [ ] Detección de manos y tracker
- [ ] Conteo de dedos y alfabeto
- [x] Chat compartido y voz (probado con el teclado)
- [x] Ampliación: traducción a otro idioma
- [ ] Ampliaciones
