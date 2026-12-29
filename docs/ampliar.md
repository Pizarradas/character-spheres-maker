# Ampliar el catálogo

Las figuras miran hacia **-Y**, el suelo está en **Z = 0** y el lado que se escribe es **+X**. El otro sale por simetría.

Al terminar, ejecuta `python -m pytest`. Lo que añadas a las tablas del catálogo se prueba solo: que haya una única raíz, que sea simétrico y que la piel cierre.

## Una figura de esferas

Añade una entrada a `BODIES` en `catalog/zspheres.py`. Cada rama es `(origen, parte, esferas)` y cada esfera, `(x, y, z, radio)`:

```python
'chest': (('torso', 2), 'torso', ((.032, -.040, .716, .0300),)),
# nace de la tercera esfera del torso
```

`_body` completa las manos y los pies.

Los animales van en `catalog/zanimals.py`, con el mismo formato y una lista de cuencas: `(rama, número de esfera, dirección, tamaño, nombre)`. Comprueba cada figura con **Revisar figura**: las pruebas exigen que no dé avisos.

## Un cuerpo estructurado

Añade una entrada a `STRUCTURES` en `catalog/structures.py`. Aparecerá en el menú sin tocar nada más.

```python
'TEEN': dict(
    name="Adolescente", about="Hombros estrechos y piernas largas",
    torso=(...), neck=(...), head=(...), shoulder=(...),
    arm=(...), hip=(...), leg=(...),
    hand=.0220, fingers=(1.0, .94), foot=(.90, 0), muscles='TEEN', bits=()),
```

- Cada esfera es `(x, y, z, ancho, fondo, largo)`, con la altura total como unidad.
- `arm` lleva codo y muñeca; `leg`, rodilla y tobillo. **Una esfera por articulación:** el grosor intermedio va en los volúmenes.
- `hand` es la mitad del ancho de la palma y `fingers`, `(cuánto se cierran, grosor)`.
- `foot` es `(tamaño, inclinación)`. Con inclinación 0 el pie apoya entero; con 0,62 queda de puntillas.

Después añade sus músculos a `MASSES`, con la misma clave:

```python
("Gemelo", 'leg', .70, (.03, .44), 1.04, (1.08, .92, 2.25), 1),
# nombre, parte, posición a lo largo, (afuera, atrás), tamaño, forma, signo
```

La posición va de 0 a 1 a lo largo de la extremidad. Codo y rodilla quedan en 0,52 y 0,58, y se ajustan a cada cuerpo. Con signo -1, el volumen excava.

## Un maniquí

Añade una entrada a `FIGURES` en `catalog/mannequins.py`. Cada parte es una lista de secciones: posición, semiejes y, si ahí va una junta, su tipo y su arco.

- `CUT`: junta recta o en arco.
- `FRONT_ARC`: el arco solo se marca por delante, como en el pecho.
- `SLOPE`: solo en la cadera. La ingle sube con esa inclinación, en radianes.

`foot` admite un tercer valor: `False` deja el pie liso, sin dedos.

## Un animal con formas achatadas

Escribe una función en `catalog/animals.py` y regístrala en `ANIMALS`.

```python
def gusano():
    t = start((0, 0, .2), .2, 'torso')
    chain(t, 0, [(0, -.3, .2, .18), (0, -.6, .25, .15)], 'head')
    chain(t, 0, [(0, .3, .18, .16), (0, .6, .1, .05)], 'tail')
    return t


ANIMALS = {
    'WORM': ("Gusano", "Una sola cadena", gusano),
    ...
}
```

- `start` crea la raíz y `chain` añade esferas en cadena: `(x, y, z, radio)` y, si hace falta, una forma al final.
- Con `x` distinto de 0 se crean los dos lados.
- Da más peso a las masas que mandan: paletilla y anca en un cuadrúpedo, o la espalda en una criatura.
- Usa las partes de `anatomy/labels.py`. De ellas dependen las proporciones, las poses y las articulaciones.

## Una pose

Añade una entrada a `POSES` en `anatomy/poses.py`.

```python
'POINT': ("Señalar", "Un brazo al frente", dict(
    arm=((.20, -.95, .10), (.05, -1, .05)), leg=((.07, -.10, -.99), (.02, .12, -.99)),
    arm2=((.20, .05, -.98), (.10, -.36, -.93)), leg2=((.07, -.10, -.99), (.02, .12, -.99)),
    spine=(0, 0), head=0)),
```

Cada extremidad son dos direcciones: antes y después del codo o la rodilla. `arm2` y `leg2` son las del otro lado; sin ellas, la pose es simétrica.

## Una pieza

`catalog/pieces.py` reúne las piezas en `builtin()`. Lo más cómodo es construirla en una figura y extraerla con `extract`. Para que tenga botón, añádela a `BUILTIN` en `blender/panels.py`.

## Una herramienta

1. Escribe el operador en el módulo de `blender/operators/` que corresponda a la tarea.
2. Añádelo a `CLASSES` al final de ese archivo.
3. Ponle botón en `blender/panels.py`.

Si hace cálculos sobre la figura, llévalos a `anatomy` o `core` y deja en el operador solo la llamada. Así se pueden probar sin Blender.
