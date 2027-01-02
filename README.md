# Character Spheres Maker

A Blender add-on for blocking out characters and animals with spheres. You place the spheres, the add-on links each one to its parent with more spheres, and you get a light all-quad mesh that follows the structure and is ready to sculpt.

*The add-on interface and the linked docs are currently in Spanish. Button names below are shown as they appear in Blender, with their English meaning in parentheses.*

![Woman, man and minotaur, front and back: spheres, light mesh and skin](docs/images/esferas.png)

The add-on is called **Body Spheres** inside Blender.

## Features

Everything you create is made of round spheres and the links between them. Start from a single sphere, or from one of these:

- 11 base figures: woman, man, minotaur and eight animals
- 4 jointed mannequins
- 10 stylized characters, each available in six body shapes

The light skin is a quad mesh with density from 1 to 6. It follows the sphere structure, so fingers and legs don't merge with each other. You can also switch to a blended skin, separate masses or a jointed mannequin.

When you rotate part of a limb, it bends at the elbow or knee, wherever you pull from. Hands and feet are complete, and every finger and toe is articulated. Figures with two arms and two legs also come with six preset poses; anything else you pose by rotating it freely.

There are tools to add eye and mouth sockets, fill in folds, and put support spheres around joints. A structure check warns you about spots that would give a pinched mesh.

When you're done, convert the figure to a regular quad mesh. If you change the spheres later, **Actualizar malla** (Update mesh) rebuilds it and keeps your sculpting, colors, weights and materials. You can add a skeleton or keep the density levels as editable subdivision levels.

![The six poses on the woman, the man and the minotaur](docs/images/poses.png)

![Fox, dog, spider, octopus, elephant, bird, fish and snake: spheres above, skin below](docs/images/animales.png)

![The Musa and Titán jointed mannequins: spheres, front and back](docs/images/maniquies.png)

![The ten stylized characters: spheres and skin](docs/images/personajes.png)

## See it in action

[![An animated fox in a shirt walking on a blue set](https://pizarradas.github.io/character-spheres-fox/medios/compartir-en.png)](https://pizarradas.github.io/character-spheres-fox/en/)

This fox was built from 369 spheres with Body Spheres and AI, then rigged and animated. The [project page](https://pizarradas.github.io/character-spheres-fox/en/) walks through the process, compares the meshes and has the files to download. It's also in [Spanish](https://pizarradas.github.io/character-spheres-fox/), [French](https://pizarradas.github.io/character-spheres-fox/fr/) and [Chinese](https://pizarradas.github.io/character-spheres-fox/zh/).

## Installation

You need Blender 4.2 or later. Automated tests run on Blender 5.2.

1. Download `body_spheres-X.Y.Z.zip` from the Releases section, or build it with `python scripts/build.py`.
2. In Blender: **Edit > Preferences > Get Extensions > corner menu > Install from Disk**.
3. In the 3D Viewport, press **N** and open the **Body Spheres** tab.

## Getting started

1. Click **Figura de esferas** (Sphere figure) and choose Mujer (Woman), Hombre (Man) or Minotauro (Minotaur).
2. Click **Editar esferas** (Edit spheres), then press **R**. Drag a forearm or a leg.
3. Switch to **Piel** (Skin) and raise **Densidad** (Density) to go from the light mesh to a smooth surface.
4. In the **Pasar a malla** (Convert to mesh) panel, click **Crear malla** (Create mesh) to get a regular Blender object. Your spheres are kept, just hidden.

The [user guide](docs/guia-de-uso.md) explains every tool.

## Project structure

```
addon/body_spheres/    the add-on
  core/                engine: sphere tree and mesh
  anatomy/             joints, proportions, poses and volumes
  catalog/             bodies, animals, creatures and parts
  blender/             operators, editor and panels
docs/                  documentation
scripts/               packaging, images and sample scenes
tests/                 tests
outputs/               all generated files (not committed to Git)
```

The first three layers only use numpy and work without Blender. See [architecture](docs/arquitectura.md) for details.

## Documentation

| Document | What it covers |
| --- | --- |
| [User guide](docs/guia-de-uso.md) | Creating, posing and converting figures |
| [Architecture](docs/arquitectura.md) | How the code is organized and why |
| [Extending the catalog](docs/ampliar.md) | Adding bodies, animals, poses or parts |
| [Development](docs/desarrollo.md) | Testing, packaging and publishing |
| [Changelog](CHANGELOG.md) | Version history |

## License

[MIT](LICENSE). Body Spheres is an independent project, not affiliated with or endorsed by any other software vendor. Blender is a trademark of the Blender Foundation.
