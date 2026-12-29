# Guía de uso

Todo está en la vista 3D: pulsa **N** y abre la pestaña **Body Spheres**.

## Crear

| Botón | Qué da |
| --- | --- |
| Figura de esferas | Mujer, hombre, minotauro, zorro, perro, araña o pulpo. Solo esferas y enlaces |
| Esfera suelta | Empezar de cero, también solo con esferas |
| Cuerpo estructurado | Mujer u hombre en dos capas. Con formas y músculos |
| Maniquí | Heroína o héroe con juntas, de perfiles marcados |
| Personaje estilizado | Una especie combinada con una forma de cuerpo |
| Figura humana | Proporciones ajustables y siete tipos de cuerpo |
| Animal | Cuadrúpedos, aves, peces y criaturas |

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
- **Separa las ramas.** Si dos hijos salen casi en la misma dirección, sus caras se aprietan. Añade una esfera intermedia y ramifica desde ella.

En **Piel** eliges el acabado:

| Acabado | Qué hace |
| --- | --- |
| Adaptativa | Quads que siguen la estructura. **Densidad** 1 es la caja mínima, 2 la malla facetada y 4 una superficie suave. **Anillos** añade cortes entre esferas |
| Unificada | Una superficie uniforme que funde lo que se toca |

**Pasar a solo esferas** convierte una figura con formas y volúmenes. Los elimina, así que revisa el resultado. Puedes deshacerlo.

## Editar

Pulsa **Editar esferas**. Estas teclas funcionan mientras editas.

| Tecla | Herramienta | Cómo se usa |
| --- | --- | --- |
| Q | Añadir | Arrastra desde una esfera, o un tramo para insertar |
| G | Mover | Una esfera, o un tramo para llevarte la rama |
| S | Tamaño | Arrastra a los lados |
| F | Forma | A los lados, ancho; arriba y abajo, alto. No está en figuras de esferas |
| R | Rotar | Gira desde la articulación. Con Ctrl, desde esa esfera |
| V | Volumen | Arrastra sobre la figura. Con Ctrl, excava. No está en figuras de esferas |

| Tecla | Acción |
| --- | --- |
| A | Cambiar entre esferas y piel |
| X | Activar o quitar la simetría |
| Alt + clic | Borrar una esfera |
| Supr | Borrar la rama |
| Ctrl + Z | Deshacer |
| H | Ocultar la ayuda |
| Esc | Terminar |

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

## Si va lento

- Trabaja en la vista **Esferas**.
- Baja **Detalle** en **Acabado de la piel** y súbelo al final.
- El maniquí es el acabado más lento: puede tardar más de diez segundos.
