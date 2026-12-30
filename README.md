# Character Spheres Maker

Create characters, animals and creatures in Blender from spheres. You place **spheres**, each one connected to its parent by link spheres, and the add-on turns them into a **light all-quad mesh** that follows the structure, ready to sculpt.

*The add-on interface and the linked docs are currently in Spanish. Button names below are shown as they appear in Blender, with their English meaning in parentheses.*

![Woman, man and minotaur, front and back: spheres, light mesh and skin](docs/images/esferas.png)

The add-on is called **Body Spheres** inside Blender.

## Features

- **Spheres only.** Everything the add-on creates is made of round spheres and the links between them: eleven base figures, four jointed mannequins and ten stylized characters with six body shapes. Or start from a single sphere.
- **Light skin.** Quads that follow the body, with density from 1 to 6. Fingers and legs never merge with each other.
- **Modeling aids:** eye and mouth sockets, filled folds, support spheres for joints and a structure check.
- **Joint recognition.** When you rotate, the body bends at the elbow or knee, wherever you pull from.
- **Six poses** for figures with two arms and two legs, and free rotation for everything else.
- **Complete hands and feet**, with every finger and toe articulated.
- **Other finishes:** blended skin, separate masses or a jointed mannequin.
- **Quad mesh output**, with an optional skeleton or editable subdivision levels.

![The six poses on the woman, the man and the minotaur](docs/images/poses.png)

![Fox, dog, spider, octopus, elephant, bird, fish and snake: spheres above, skin below](docs/images/animales.png)

![The Musa and Titán jointed mannequins: spheres, front and back](docs/images/maniquies.png)

![The ten stylized characters: spheres and skin](docs/images/personajes.png)

## See it in action

[![An animated fox in a shirt walking on a blue set](https://pizarradas.github.io/character-spheres-fox/medios/compartir-en.png)](https://pizarradas.github.io/character-spheres-fox/en/)

This fox was built from 369 spheres with Body Spheres and AI, then rigged and animated. The [project page](https://pizarradas.github.io/character-spheres-fox/en/) shows the process, a mesh comparison and the files to download. Also in [Spanish](https://pizarradas.github.io/character-spheres-fox/), [French](https://pizarradas.github.io/character-spheres-fox/fr/) and [Chinese](https://pizarradas.github.io/character-spheres-fox/zh/).

## Installation

You need Blender 4.2 or later. Automated tests run on Blender 5.2.

1. Download `body_spheres-X.Y.Z.zip` from the Releases section, or build it with `python scripts/build.py`.
2. In Blender: **Edit > Preferences > Get Extensions > corner menu > Install from Disk**.
3. In the 3D Viewport, press **N** and open the **Body Spheres** tab.

## Getting started

1. Click **Figura de esferas** (Sphere figure) and choose Mujer (Woman), Hombre (Man) or Minotauro (Minotaur).
2. Click **Editar esferas** (Edit spheres), then press **R**. Drag a forearm or a leg.
3. Switch to **Piel** (Skin) and raise **Densidad** (Density) to go from the light mesh to a smooth surface.
4. Use **Pasar a malla** (Convert to mesh) to get a regular Blender object.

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
| [Architecture](docs/arquitectura.md) | Understanding the code and its design decisions |
| [Extending the catalog](docs/ampliar.md) | Adding bodies, animals, poses or parts |
| [Development](docs/desarrollo.md) | Testing, packaging and publishing |
| [Changelog](CHANGELOG.md) | Version history |

## License

[MIT](LICENSE). Body Spheres is an independent project, not affiliated with or endorsed by any other software vendor. Blender is a trademark of the Blender Foundation.
