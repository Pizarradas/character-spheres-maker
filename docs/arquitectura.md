# Arquitectura

## Idea central

Una figura es un **árbol de esferas** (`core.Tree`). Cada esfera guarda posición, radio, forma, orientación, padre, pareja simétrica y parte del cuerpo. Todo lo demás se calcula a partir de ahí: la vista, la piel, las poses y el esqueleto. La malla nunca es la fuente de verdad.

## Capas

```
blender  →  catalog  →  anatomy  →  core
interfaz    figuras     cuerpo      geometría
```

Cada capa solo conoce a las que tiene a su derecha. `tests/test_architecture.py` lo comprueba en cada cambio, y también que ninguna salvo `blender` importe `bpy`.

### `core`: motor

| Módulo | Contenido |
| --- | --- |
| `rotation` | Cuaterniones y reflejo de la simetría |
| `tree` | `Tree`: datos y edición (añadir, mover, girar, igualar lados) |
| `links` | Agrupa tramos en cadenas continuas: tronco, brazo, dedo |
| `spheres` | Vista de esferas, con enlaces o con tramos |
| `adaptive` | Piel ligera: del árbol a una malla de quads |
| `review` | Avisos sobre la estructura |
| `field` | Distancia de cada punto a la figura |
| `surface` | Del campo a una malla cerrada de quads |
| `pieces` | Reparto en masas y grupos de caras |
| `mannequin` | Piel cortada en piezas con juntas |
| `carry` | Dónde estaba cada punto antes de editar las esferas |

### `anatomy`: conocimiento del cuerpo

| Módulo | Contenido |
| --- | --- |
| `labels` | Nombres de las partes |
| `skeleton` | Recorridos y articulaciones |
| `proportions` | Tipos de cuerpo y proporciones |
| `volumes` | Músculos, rostro y cuencas |
| `poses` | Posturas y apoyo de los pies |
| `attach` | Colocar y sustituir piezas |
| `storage` | Piezas y figuras en JSON |

### `catalog`: lo que se ofrece

Casi todo son tablas de medidas: `figures`, `animals`, `mannequins`, `characters`, `humanoid`, `extremities` y `pieces`. Es la capa que más debe crecer. Ver [ampliar el catálogo](ampliar.md).

### `blender`: integración

| Módulo | Contenido |
| --- | --- |
| `registration` | Alta y baja del complemento |
| `properties` | Datos guardados en el objeto y en la ventana |
| `figure` | Paso entre el objeto y el árbol. `commit` guarda y redibuja |
| `editor` | Edición directa con el ratón |
| `operators/` | Botones, agrupados por tarea |
| `panels`, `guides`, `materials` | Lo que se ve |
| `transfer` | Actualizar una malla sin perder lo pintado ni lo esculpido |
| `library`, `own_head` | Biblioteca del usuario y cabeza propia |

## Piel ligera

Es la malla de quads que sigue la estructura. El planteamiento parte del algoritmo académico B-Mesh (Ji, Liu y Wang, 2010). El código es propio.

1. **Caja.** La raíz, las ramificaciones y los dobleces cerrados son cajas divididas en celdas. Cada rama recibe la celda que mejor apunta a ella. Se elige la caja más sencilla que cumple tres cosas: las ramas se desvían poco, cada celda rodea a su rama (si un lado pasa por el eje, la piel cae del revés) y las caras libres cubren el resto de la esfera (si una sola tapa media cabeza, se hunde). Una rama que atraviesa a una hermana sale de ella; eso solo vale para la jaula, el árbol no cambia. De cada par simétrico se construye la rama del lado +X, sin mirar cuál se creó antes.
2. **Barrido.** De cada celda sale un tubo de anillos de cuatro lados. No pone anillos hasta la distancia a la que deja de cruzarse con las ramas vecinas.
3. **Densidad.** Cada nivel aplica Catmull-Clark y vuelve a apoyar los vértices en las esferas, abriendo las caras que queden plegadas. Donde no caben todos los vértices, los de esa zona quedan sueltos: se mueven en bloque y pueden separarse de las esferas hasta un 3 % del radio. Un último repaso trata solo las caras que siguen del revés, con holgura de hasta un 12 % en el primer nivel y un 5 % en los siguientes. El borde de las cuencas se suelta la mitad, porque ahí el filo es la forma.

**Cuencas.** Son volúmenes que hunden. Ocupan una celda de la caja, como una rama, pero la cara se mete hacia dentro: borde, pared y fondo. **Relleno.** Ensancha y rellena el pliegue junto a la ramificación y se apaga a 1,7 radios de ella, para no unir dedos ni piernas. No cambia el número de caras.

| | B-Mesh | Aquí |
| --- | --- | --- |
| Uniones | Envolvente convexa, con triángulos | Caja con celdas, siempre quads y cerrada |
| Ajuste | A todas las esferas | Solo a las vecinas en el árbol: lo cercano no se funde |
| Simetría | No se trata | Se construye un lado y se refleja |

## De las esferas a la piel fundida

1. `links` ordena los tramos en cadenas.
2. `field` mide la distancia a cada cadena y funde las que nacen unas de otras.
3. `surface` extrae la malla: una pasada gruesa localiza la superficie y otra fina solo trabaja cerca de ella.
4. En el maniquí, manos y pies se calculan aparte con 2,1 veces más detalle, porque un dedo apenas ocupa dos celdas de la rejilla general.

## Actualizar una malla

Al crearla, la malla guarda dos cosas: la forma de partida de cada vértice (atributo `bs_base`) y una copia del árbol. Lo esculpido es la diferencia entre la malla y su forma de partida.

1. Cada esfera tiene una identidad (`uid`), que no cambia al borrar o añadir otras.
2. `carry` mide cada punto de la piel nueva desde su tramo más cercano y lo coloca en el mismo sitio del árbol antiguo.
3. Si las caras son las mismas, `transfer` mueve los vértices y no toca nada más. Si no, busca el punto en la malla anterior y copia de allí el relieve y los datos.

## Estructura y volumen

- Una **esfera** forma tramo y puede ser articulación.
- Un **volumen** cuelga de una esfera, no tiene hijos y sigue sus movimientos. En las figuras nuevas solo excava (cuencas y muescas) o es una bola suelta (ojos, dientes). Los que suman quedan para figuras de versiones anteriores.
- Una **esfera unida** ensancha a su padre sin cortar la cadena: es la forma de hacer un torso ancho con esferas redondas.

`skeleton.joints` deduce las articulaciones en figuras con dos brazos y dos piernas. Codo y rodilla son el punto más fino del centro de la extremidad. En el resto de figuras articulan todas las esferas que tienen continuación. `skeleton.handle` traduce «tiro de aquí» en «gira desde esta articulación».

El **lado** de una esfera lo da `Tree.sides`: se decide donde nace la extremidad y lo hereda toda ella. No se debe deducir del orden de los índices, que depende de qué lado se modeló primero.

## Decisiones

- **Todo se crea con esferas redondas.** Es lo que hace que cualquier figura se edite igual. Las formas achatadas solo se conservan para abrir archivos antiguos.
- **Nombres propios.** Ni el código ni los textos usan nombres de otros programas; `tests/test_naming.py` lo comprueba.
- **El identificador interno sigue siendo `body_spheres`.** Los archivos `.blend` guardan los datos con ese nombre. Cambiarlo dejaría sin edición las figuras ya creadas.
- **Las propiedades guardadas no se renombran ni se reordenan.** Se pueden añadir, siempre con un valor por defecto.
- **La vista de esferas es para trabajar y la piel, para comprobar.** Calcular la piel es lo más lento del sistema.
- **Las articulaciones se deducen, no se guardan.** Así funcionan también en archivos antiguos. A cambio, engordar mucho un codo puede moverlo de sitio.

## Límites conocidos

- El orden de creación aún mueve las juntas del maniquí, menos de una celda de la rejilla.
- En la piel ligera, varias ramas muy juntas dejan algunas caras apretadas en la unión.
- Las cuencas solo existen en las figuras de solo esferas, y en la piel ligera cada una necesita sitio en su esfera.
- `review` usa umbrales ajustados con las figuras incluidas: puede callar problemas leves.
- Las poses predefinidas no cubren cuadrúpedos.
- No se pueden marcar articulaciones a mano.
- Al actualizar una malla con otras caras se pierden las UV, las costuras y los pliegues de arista, y el esqueleto no se recoloca.
- Una malla creada guarda un enlace a sus esferas: si la llevas a otro archivo, van con ella.
- El esqueleto trata cada mano como una pieza en el acabado de maniquí.
- La piel es una base para esculpir, no anatomía detallada.
