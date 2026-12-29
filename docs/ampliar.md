# Ampliar el catálogo

Las figuras miran hacia **-Y**, el suelo está en **Z = 0** y el lado que se escribe es **+X**. El otro sale por simetría.

Al terminar, ejecuta `python -m pytest`. Lo que añadas a las tablas del catálogo se prueba solo: que haya una única raíz, que sea simétrico y que la piel cierre.

## Una figura de esferas

Añade una entrada a `BODIES` en `catalog/figures.py`. Cada rama es `(origen, parte, esferas)` y cada esfera, `(x, y, z, radio)`:

```python
'chest': (('torso', 2), 'torso', ((.032, -.040, .716, .0300),)),
# nace de la tercera esfera del torso
```

`_body` completa las manos y los pies.

Los animales van en `catalog/animals.py`, con el mismo formato y una lista de cuencas: `(rama, número de esfera, dirección, tamaño, nombre)`. Comprueba cada figura con **Revisar figura**: las pruebas exigen que no dé avisos.

## Un maniquí

Añade una entrada a `FIGURES` en `catalog/mannequins.py`. Cada parte es una lista de esferas:

```python
(0, -.004, .775, .0500, .013, FRONT_ARC, .44)
# x, y, z, radio, separación, junta y arco
```

Con separación, la esfera lleva una hermana igual a cada lado: así se ensancha el torso sin achatar nada. La junta y el arco solo se escriben donde haya corte:

- `CUT`: junta recta o en arco.
- `FRONT_ARC`: el arco solo se marca por delante, como en el pecho.
- `SLOPE`: solo en la cadera. La ingle sube con esa inclinación, en radianes.

- `extra` añade esferas hijas, como el glúteo, y `notches`, huecos, como los de codos y rodillas.
- `foot` admite un tercer valor: `False` deja el pie liso, sin dedos.

## Un personaje

Las especies están en `SPECIES` y los cuerpos en `BODIES`, en `catalog/characters.py`. Las tablas admiten una forma `(ancho, fondo, alto)` porque es más cómodo escribirlas así. Al construir la figura, `Tree.rounded` cambia cada forma alargada por tres esferas en fila.

Las pruebas exigen que toda figura del catálogo esté hecha solo con esferas.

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
