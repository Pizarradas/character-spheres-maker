# Historial de cambios

## [0.11.0] - 2026-12-29

Mejoras a partir de tutoriales de ZSpheres. Las fuentes están en `docs/investigacion-zspheres.md`.

- Cuencas para ojos, boca y orificios en las figuras de solo esferas.
- «Membrana» rellena axilas, ingles y la base de los dedos.
- «Reforzar articulación» añade esferas de apoyo a los dos lados de un codo o una rodilla.
- «Revisar figura» avisa de lo que daría una malla apretada y propone el arreglo.
- «Crear malla con niveles» guarda cada densidad como un nivel de Multirresolución.
- Al editar: un clic en un tramo inserta una esfera; Mayús crea una hija del mismo tamaño y, al rotar, gira sobre el propio eje.
- Mujer y Hombre nuevos: palma con base y nudillos, y torso y espalda retocados. Las figuras ya guardadas no cambian.

## [0.10.1] - 2026-12-29

Corrección de errores.

- Salir de «Editar esferas» ya no da error ni deja la ayuda y los contornos en pantalla.
- Abrir otro archivo o desactivar el complemento durante la edición ya no llena la consola de errores.
- El acabado Maniquí funciona cuando una mano, un pie o una pierna cruza el centro del cuerpo con la simetría activa.

## [0.10.0] - 2026-12-29

Vuelta a la base: figuras hechas solo con esferas.

- Figuras de esferas: Mujer, Hombre, Minotauro, Zorro, Perro, Araña y Pulpo. Solo esferas, unidas por esferas de enlace.
- Piel adaptativa: malla ligera de quads que sigue la estructura, con densidad y anillos ajustables. Dedos y piernas nunca se funden entre sí.
- «Esfera suelta» empieza también en este modo.
- «Pasar a solo esferas» convierte cualquier figura anterior.
- Licencia MIT.
- Las figuras con formas y volúmenes siguen disponibles y se abren igual que antes.

## [0.9.0] - 2026-12-29

Primera versión en repositorio propio. Genera las mismas figuras que la 0.8.0.

- Código repartido en cuatro capas: motor, anatomía, catálogo e integración con Blender.
- El motor funciona sin Blender instalado.
- Los cuerpos estructurados y los maniquíes se añaden escribiendo solo datos.
- Pruebas automáticas, paquete, imágenes y escenas generados por scripts.

## [0.8.0] - 2026-12-29

- Cuerpos estructurados en dos capas: articulaciones y volúmenes.
- Articulaciones reconocidas y marcadas en naranja. Rotar dobla siempre por ellas.
- La musculatura se ajusta al codo y la rodilla de cada figura.

## [0.7.1] - 2026-12-29

- Manos y pies con estructura de ZSpheres y más detalle en los maniquíes.
- Bases nuevas: Zorro y Bestia.
- El esqueleto tiene un hueso raíz.
- La cabeza propia sigue al cuello y su panel ya no se bloquea.
- Al cambiar una mano, un pie o una cabeza se conserva el tamaño.
- Igualar lados crea las esferas que faltan y quita las que sobran.
- Los pies de puntillas apoyan los dedos al cambiar de pose.

## [0.7.0] - 2026-12-24

- Maniquíes con juntas y personajes estilizados.
