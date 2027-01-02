# Guía de uso

Todo está en la vista 3D: pulsa **N** y abre la pestaña **Body Spheres**.

## Crear

| Botón | Qué da |
| --- | --- |
| Figura de esferas | Mujer, hombre, minotauro, zorro, perro, araña, pulpo, elefante, pájaro, pez o serpiente. Solo esferas y enlaces |
| Esfera suelta | Empezar de cero, también solo con esferas |
| Maniquí | Heroína, Héroe, Musa o Titán: figuras con juntas, también solo con esferas. Musa es una bailarina de piernas largas; Titán, un forzudo rechoncho. Los dos llevan mallas cortas y el pie liso |
| Personaje estilizado | Una especie combinada con una forma de cuerpo, solo con esferas |

## Las dos vistas

- **Esferas:** para trabajar. Es la rápida.
- **Piel:** para comprobar el resultado.

Las figuras de versiones anteriores, con formas y volúmenes, usan estos colores:

| Color | Significado |
| --- | --- |
| Naranja | Articulación: desde aquí se dobla |
| Rojo | Esfera de forma: da grosor, no dobla |
| Azul | Volumen que suma |
| Azul oscuro | Volumen que excava |
| Beige | Tramo entre dos esferas |

Para ver los colores, el sombreado Sólido debe tener el color en **Material**.

Todo lo que se crea ahora usa solo tres tonos: claro para las esferas que editas y dos oscuros, alternos, para los enlaces.

## Figuras de esferas

Todo son esferas. Los enlaces se calculan solos: pasan del tamaño del padre al del hijo.

- **Para ensanchar una zona, pon esferas hermanas** a los lados. Así están hechos los torsos de los maniquíes y de los personajes.
- **Para dar forma, añade esferas**, no las achates. Un gemelo es una esfera más ancha en la pierna; un pecho es una esfera hija del torso.
- **Una esfera hija solo se une a su padre.** Lo que está cerca pero no unido queda separado en la malla.
- **Da el glúteo con la cadera.** Colócala algo hacia atrás en la cadena de la pierna: una esfera aparte ahí pliega la malla.
- **Separa las ramas.** Si dos hijos salen casi en la misma dirección, sus caras se aprietan. Añade una esfera intermedia y ramifica desde ella.

En **Piel** eliges el acabado:

| Acabado | Qué hace |
| --- | --- |
| Ligera | Quads que siguen la estructura. **Densidad** 1 es la caja mínima, 2 la malla facetada y 4 una superficie suave. **Anillos** añade cortes entre esferas. **Relleno** cierra axilas, ingles y la base de los dedos |
| Fundido | Una superficie uniforme que une lo que se toca |
| Por piezas | Masas separadas que se solapan. Es el de los personajes |
| Maniquí | Silueta continua cortada por juntas finas |

**Pliegue.** Al elegir una esfera de la que nacen varias ramas aparece este ajuste: 0 marca la unión, 1 sigue el de la figura y 2 la rellena. Sirve para tener nudillos marcados y hombros suaves. No actúa a lo largo de una misma cadena. En la piel ligera, bajar de 1 solo se nota si la figura tiene **Relleno**.

**Cuencas.** Una cuenca hunde la malla y crea bucles a su alrededor: sirve para ojos, boca u orificios. **Piezas > Cuencas de ojos y boca** las coloca todas; con **V** abres una donde quieras. Las figuras de esferas ya las traen; para quitar una, bórrala con Alt + clic en la vista Esferas. En el acabado Ligera se ven limpias desde densidad 3.

**Pasar a solo esferas** convierte una figura de una versión anterior, con formas y volúmenes. Los elimina, así que revisa el resultado. Puedes deshacerlo.

## Buenas prácticas

1. Empieza por la cadera y deja los dedos para el final.
2. Coloca todo con densidad 1. Sube a 2 y a 3 cuando la silueta funcione.
3. Cambia de tamaño poco a poco de una esfera a la siguiente.
4. Da a cada rama su propia dirección. Si dos coinciden, ramifica desde otra esfera.
5. Refuerza codos y rodillas antes de doblarlos.
6. Pasa **Revisar figura** antes de crear la malla.

## Editar

Pulsa **Editar esferas**. Estas teclas funcionan mientras editas.

| Tecla | Herramienta | Cómo se usa |
| --- | --- | --- |
| Q | Añadir | Arrastra desde una esfera. Haz clic en un tramo para insertar. Con Mayús, la nueva es del mismo tamaño |
| G | Mover | Una esfera, o un tramo para llevarte la rama |
| S | Tamaño | Arrastra a los lados |
| F | Forma | A los lados, ancho; arriba y abajo, alto. No está en figuras de esferas |
| R | Rotar | Gira desde la articulación. Con Ctrl, desde esa esfera. Con Mayús, sobre su propio eje, como al girar la muñeca |
| V | Volumen | Arrastra sobre la figura. Con Ctrl, excava. En figuras de esferas se llama **Cuenca** y solo hunde |

| Tecla | Acción |
| --- | --- |
| A | Cambiar entre esferas y piel |
| X | Activar o quitar la simetría |
| Alt + clic | Borrar una esfera |
| Supr | Borrar la rama |
| Ctrl + Z | Deshacer |
| H | Ocultar la ayuda |
| Esc | Terminar |

## Revisar

**Revisar figura** busca lo que daría una malla apretada: ramas que nacen en el mismo sitio, esferas ocultas, ramificaciones muy juntas, codos cerrados sin apoyo o partes que se atraviesan. Pulsa un aviso para ir a su esfera y ver cómo arreglarlo. No corrige nada por su cuenta y no detecta todos los problemas: mira también la piel.

**Reforzar articulación** pone una esfera a cada lado de la elegida. Sin nada elegido, el botón refuerza codos y rodillas. Hazlo antes de doblarlos mucho.

## Posar

1. Elige una pose en **Proporciones y pose**, si la figura tiene dos brazos y dos piernas.
2. Afina con **R**. Quita la simetría con **X** para mover un solo lado.
3. Para doblar un dedo, tira de su yema. Para mover toda la mano, tira de un nudillo.

Las poses asimétricas desactivan la simetría. **Igualar lados** copia un lado sobre el otro: crea las esferas que faltan y **borra las que sobran**.

## Piezas y biblioteca

En **Piezas** hay manos, pies, cabezas, orejas, cuernos y colas. Al cambiar una mano, un pie o una cabeza, la nueva conserva el tamaño de la anterior. Con **Guardar rama elegida** creas piezas propias, disponibles en cualquier archivo.

## Usar tu propia cabeza

En **Mi cabeza**, elige una malla y pulsa **Colocar cabeza**. Seguirá al cuello al posar. Debe ser un solo objeto y mirar hacia -Y. **Soltar cabeza** la devuelve a su sitio.

## Pasar a malla

**Crear malla** genera un objeto normal y oculta las esferas, que se conservan. **Crear malla con esqueleto** añade además un hueso por tramo y un hueso «Raíz» que mueve toda la figura.

**Crear malla con niveles** aparece con la piel ligera y densidad 2 o más. Guarda cada densidad como un nivel del modificador Multirresolución: corriges el volumen en el bajo y esculpes el detalle en el alto.

### Cambiar las esferas después de esculpir

1. Elige la malla y pulsa **Volver a las esferas**.
2. Cambia la pose, el grosor o lo que necesites.
3. En **Pasar a malla**, pulsa **Actualizar** y el nombre de tu malla.

Se conserva lo esculpido, los colores, las máscaras, los pesos, los materiales y los modificadores. La versión anterior queda oculta con el nombre acabado en `_anterior`; solo se guarda la última.

- **UV.** Se conservan si solo has movido o cambiado de tamaño las esferas y la malla tiene las mismas caras. Si no, Blender te avisa y hay que rehacerlas.
- **Esqueleto.** No se mueve. Si has cambiado las articulaciones de sitio, ajústalo a mano.
- **No se puede** con claves de forma, con niveles de Multirresolución ni después de usar Remesh. El complemento te lo dice y no toca la malla.
- Las zonas de una esfera borrada se pierden, y las de una nueva salen sin esculpir.

## Si va lento

- Trabaja en la vista **Esferas**.
- Baja **Detalle** en **Acabado de la piel** y súbelo al final.
- El maniquí es el acabado más lento: puede tardar más de diez segundos.
