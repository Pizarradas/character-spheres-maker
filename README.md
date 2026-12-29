# Character Spheres Maker

Crea personajes, animales y criaturas en Blender a partir de esferas. Colocas **esferas**, cada una unida a su padre por esferas de enlace, y el complemento las convierte en una **malla ligera de quads** que sigue la estructura, lista para esculpir.

*Blender add-on to block out characters with linked spheres and turn them into a light all-quad mesh whose edge flow follows the structure. Interface and docs are in Spanish.*

![Mujer, hombre y minotauro: esferas, malla ligera y piel](docs/images/esferas.png)

El complemento se llama **Body Spheres** dentro de Blender.

## Qué hace

- **Solo esferas.** Siete figuras de partida, o una esfera suelta para empezar de cero.
- **Piel adaptativa.** Quads que siguen el cuerpo, con densidad de 1 a 6. Dedos y piernas nunca se funden entre sí.
- **Cuerpos en dos capas**, como alternativa: estructura y volúmenes musculares encima.
- **Articulaciones reconocidas.** Al rotar, el cuerpo dobla por el codo o la rodilla, tires de donde tires.
- **Seis poses** para figuras con dos brazos y dos piernas, y rotación libre para todo lo demás.
- **Manos y pies completos**, con todos los dedos articulados.
- **Otros acabados:** piel fundida, masas separadas o maniquí con juntas.
- **Salida a malla** de quads, con esqueleto opcional.

![Las seis poses en los dos maniquíes](docs/images/poses.png)

![Animales y criaturas incluidos](docs/images/animales.png)

## Instalar

Necesitas Blender 4.2 o posterior. Las pruebas automáticas se ejecutan con Blender 5.2.

1. Descarga `body_spheres-X.Y.Z.zip` de la sección Releases, o créalo con `python scripts/build.py`.
2. En Blender: **Editar > Preferencias > Obtener extensiones > menú de la esquina > Instalar desde el disco**.
3. En la vista 3D, pulsa **N** y abre la pestaña **Body Spheres**.

## Primeros pasos

1. Pulsa **Figura de esferas** y elige Mujer, Hombre o Minotauro.
2. Pulsa **Editar esferas** y después **R**. Arrastra un antebrazo o una pierna.
3. Cambia a **Piel** y sube la **Densidad** para pasar de la malla ligera a la superficie suave.
4. Con **Pasar a malla** obtienes un objeto normal de Blender.

La [guía de uso](docs/guia-de-uso.md) explica todas las herramientas.

## Cómo está organizado

```
addon/body_spheres/    el complemento
  core/                motor: árbol de esferas y malla
  anatomy/             articulaciones, proporciones, poses y volúmenes
  catalog/             cuerpos, animales, criaturas y piezas
  blender/             operadores, editor y paneles
docs/                  documentación
scripts/               paquete, imágenes y escenas de ejemplo
tests/                 pruebas
outputs/               todo lo que se genera (no se sube a Git)
```

Las tres primeras capas solo usan numpy y funcionan sin Blender. Más detalle en [arquitectura](docs/arquitectura.md).

## Documentación

| Documento | Para qué |
| --- | --- |
| [Guía de uso](docs/guia-de-uso.md) | Crear, posar y convertir figuras |
| [Arquitectura](docs/arquitectura.md) | Entender el código y sus decisiones |
| [Ampliar el catálogo](docs/ampliar.md) | Añadir cuerpos, animales, poses o piezas |
| [Desarrollo](docs/desarrollo.md) | Probar, empaquetar y publicar |
| [Cambios](CHANGELOG.md) | Historial de versiones |

## Licencia

[GPL-3.0 o posterior](LICENSE).
