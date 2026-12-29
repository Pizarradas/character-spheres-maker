# Qué se ha tomado de ZSpheres

Resumen de los tutoriales y la documentación consultados en diciembre de 2026, y de lo que cada uno ha cambiado en Body Spheres. El código es propio: de ZBrush solo se toma el comportamiento descrito en público.

## Lo que ya está incorporado

| Lo que enseñan los tutoriales | En Body Spheres | Fuente |
| --- | --- | --- |
| Hacer clic en un enlace crea una esfera | **Añadir**: un clic en un tramo inserta una | [Maxon, esferas imán][avanzado] |
| Crear una hija del mismo tamaño que su padre | **Añadir** con Mayús | Resúmenes de búsqueda; no se ha confirmado en el manual |
| Dos esferas de apoyo por articulación, una a cada lado del pliegue | **Reforzar articulación** | [Novedge][apoyos], [3D Tea World][tea] |
| *Membrane* rellena las uniones en L y en T; se usa en la entrepierna | **Membrana** | [Maxon, piel adaptativa][piel], [comparación de esqueletos][comparar] |
| Una esfera hundida en su padre crea un hueco con bucles alrededor, para ojos y boca | **Cuenca** y **Cuencas de ojos y boca** | [Maxon, técnicas avanzadas][avanzado], [Ken_B][bucles] |
| La densidad son niveles de subdivisión de la malla | **Crear malla con niveles** | [Maxon, ajustes][ajustes] |
| Al posar, las cadenas se retuercen; se pide girar sobre un solo eje | **Rotar** con Mayús | [Mallas retorcidas][retorcer], [giro sobre el eje propio][eje] |
| Separar las ramas y no solapar esferas; revisar antes de esculpir | **Revisar figura** | [Fundamentos][fundamentos], [consejos][consejos] |
| No sacar los cuatro dedos y el pulgar de una sola esfera | Manos con base de la palma y nudillos | [HighEnd3D][mano], [EZ Hand][ez], [A human model][humano] |

## Buenas prácticas

1. Empieza por la cadera y deja los dedos para el final.
2. Coloca todo con densidad 1. Sube a 2 y a 3 cuando la silueta funcione.
3. Cambia de tamaño poco a poco de una esfera a la siguiente.
4. Da a cada rama su propia dirección. Si dos coinciden, ramifica desde otra esfera.
5. Refuerza codos y rodillas antes de doblarlos.
6. Pasa **Revisar figura** antes de crear la malla.

## Lo que no se ha copiado

- **Esferas imán:** aquí un clic en el tramo siempre crea una esfera normal.
- **Dos cuencas, una dentro de otra:** ZBrush recomienda apilarlas para un ojo más profundo. Aquí cada cuenca ya tiene borde, pared y fondo.
- **Densidad distinta en cada parte:** algunos tutoriales usan más en manos y cabeza. Aquí es una para toda la figura.
- **Membrana distinta en cada unión:** también es una para toda la figura.

## Qué no se pudo consultar

Tuts+, O'Reilly, Packt, Udemy y la biblioteca digital de Eurographics rechazaron la lectura automática. De los vídeos solo se han usado los textos publicados. Varios hilos de ZBrushCentral son antiguos y dan opiniones de quien los escribe, no comportamiento oficial.

## Más fuentes

- Creación de cuerpos: [Project Tutorials](https://theprojecttutorials.wordpress.com/2016/08/01/first-blog-post/), [primer humanoide](https://www.zbrushcentral.com/t/zsphere-modeling-humanoid-1st-attempt-any-help-appreciated/256418)
- Manos: [enfoques](https://www.zbrushcentral.com/t/how-do-you-guys-approach-zsphere-hands/239956), [dedos](https://www.zbrushcentral.com/t/zspheres-and-fingers/276312)
- Criaturas: [Creative Bloq](https://www.creativebloq.com/3d/how-to-master-zsphere-basics-on-ipad), [un dragón paso a paso](https://www.zbrushcentral.com/t/one-way-to-model-a-dragon-a-step-by-step/223180), [CGHero](https://cghero.com/tutorials/zbrush-creature-block-out-zspheres)
- Flujo de trabajo: [Novedge, piel adaptativa](https://novedge.com/blogs/design-news/zbrush-tip-adaptive-skin-workflow-for-zsphere-armatures), [Novedge, posar](https://novedge.com/blogs/design-news/zbrush-tip-zspheres-as-a-lightweight-armature-for-rapid-character-posing), [Maxon, conceptos básicos](https://help.maxon.net/zbp/en-us/Content/html/5_sculpting-and-painting_zsphere-essentials.html)
- Algoritmos y programas parecidos: [B-Mesh explicado](https://typhomnt.github.io/post/bmesh), [una versión en C++](https://github.com/CorentinDumery/BMesh), [Dust3D](https://dust3d.org/)

[avanzado]: https://help.maxon.net/zbr/en-us/Content/html/user-guide/3d-modeling/modeling-basics/creating-meshes/zspheres/advanced-techniques/advanced-techniques.html
[piel]: https://help.maxon.net/zbr/en-us/Content/html/reference-guide/tool/zsphere/adaptive-skin/adaptive-skin.html
[ajustes]: https://help.maxon.net/zbp/en-us/Content/html/4_palettes_tool-3-zsphere-settings.html
[apoyos]: https://novedge.com/blogs/design-news/zbrush-tip-zsphere-armature-setup-and-rigging-workflow
[tea]: http://3dteaworld.blogspot.com/p/tutorial.html
[comparar]: https://www.zbrushcentral.com/t/lets-compare-zsphere-skeletons/267857
[bucles]: https://www.zbrushcentral.com/t/zbrush-modeling-topology/228712
[retorcer]: https://www.zbrushcentral.com/t/mesh-twisting-using-zspheres/307727
[eje]: https://www.zbrushcentral.com/t/zspheres-rig-adaptive-skin/333772
[fundamentos]: https://www.zbrushcentral.com/t/zsphere-fundamentals/247448
[consejos]: https://www.zbrushcentral.com/t/zsphere-tips-and-tricks/228113
[mano]: https://www.highend3d.com/zbrush/tutorials/modeling-zspheres/c/quick-basic-hand-and-finger-tutorial
[ez]: https://www.zbrushcentral.com/t/tutorial-ez-zsphere-hand-good-topography/241921
[humano]: https://www.zbrushcentral.com/t/a-human-model/264829
