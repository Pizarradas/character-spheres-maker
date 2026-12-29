# Guía de uso

Todo está en la vista 3D: pulsa **N** y abre la pestaña **Body Spheres**.

## Crear

| Botón | Qué da |
| --- | --- |
| Figura de esferas | Mujer, hombre, minotauro, zorro, perro, araña, pulpo, elefante, pájaro, pez o serpiente. Solo esferas y enlaces |
| Esfera suelta | Empezar de cero, también solo con esferas |
| Cuerpo estructurado | Mujer u hombre en dos capas. Con formas y músculos |
| Maniquí | Heroína, Héroe, Musa o Titán: figuras con juntas y perfiles marcados. Musa y Titán llevan la ingle alta, el hombro en casquete y el pie liso |
| Personaje estilizado | Una especie combinada con una forma de cuerpo |
| Figura humana | Proporciones ajustables y siete tipos de cuerpo |
| Animal | Cuadrúpedos, aves, peces y criaturas, con formas achatadas |

## Las dos vistas

- **Esferas:** para trabajar. Es la rápida.
- **Piel:** para comprobar el resultado.

| Color | Significado |
| --- | --- |
| Naranja | Articulación: desde aquí se dobla |
| Rojo | Esfera de forma: da grosor, no dobla |
| Azul | Volumen que suma |
| Azul oscuro | Volumen que excava |
| Beige | Tramo entre dos esferas |

Para ver los colores, el sombreado Sólido debe tener el color en **Material**.

En las figuras de esferas solo hay tres tonos: claro para las esferas que editas y dos oscuros, alternos, para los enlaces.

## Figuras de esferas

Todo son esferas. Los enlaces se calculan solos: pasan del tamaño del padre al del hijo.

- **Para dar forma, añade esferas**, no las achates. Un gemelo es una esfera más ancha en la pierna; un pecho es una esfera hija del torso.
- **Una esfera hija solo se une a su padre.** Lo que está cerca pero no unido queda separado en la malla.
- **Da el glúteo con la cadera.** Colócala algo hacia atrás en la cadena de la pierna: una esfera aparte ahí pliega la malla.
- **Separa las ramas.** Si dos hijos salen casi en la misma dirección, sus caras se aprietan. Añade una esfera intermedia y ramifica desde ella.

En **Piel** eliges el acabado:

| Acabado | Qué hace |
| --- | --- |
| Adaptativa | Quads que siguen la estructura. **Densidad** 1 es la caja mínima, 2 la malla facetada y 4 una superficie suave. **Anillos** añade cortes entre esferas. **Membrana** rellena axilas, ingles y la base de los dedos |
| Unificada | Una superficie uniforme que funde lo que se toca |

**Cuencas.** Una cuenca hunde la malla y crea bucles a su alrededor: sirve para ojos, boca u orificios. **Piezas > Cuencas de ojos y boca** las coloca todas; con **V** abres una donde quieras. Las figuras de esferas ya las traen; para quitar una, bórrala con Alt + clic en la vista Esferas. Solo se ven en el acabado Adaptativa, y se ven limpias desde densidad 3.

**Pasar a solo esferas** convierte una figura con formas y volúmenes. Los elimina, así que revisa el resultado. Puedes deshacerlo.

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

**Crear malla con niveles** aparece con la piel adaptativa y densidad 2 o más. Guarda cada densidad como un nivel del modificador Multirresolución: corriges el volumen en el bajo y esculpes el detalle en el alto.

## Si va lento

- Trabaja en la vista **Esferas**.
- Baja **Detalle** en **Acabado de la piel** y súbelo al final.
- El maniquí es el acabado más lento: puede tardar más de diez segundos.
