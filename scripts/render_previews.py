"""Genera las imágenes del catálogo en outputs/renders.

    blender --background --factory-startup --python scripts/render_previews.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import _scene as scene  # noqa: E402
from body_spheres.anatomy.poses import POSES  # noqa: E402
from body_spheres.catalog.animals import ANIMALS  # noqa: E402
from body_spheres.catalog.mannequins import FIGURES  # noqa: E402
from body_spheres.catalog.structures import STRUCTURES  # noqa: E402

OUT = scene.ROOT / "outputs" / "renders"


def spheres():
    """De las esferas a la malla ligera y a la piel."""
    scene.reset()
    for r, kind in enumerate(("WOMAN", "MAN", "BEAST")):
        z, turn = (2 - r) * 2, 32 if kind == "BEAST" else 22
        for c, (skin, density, back) in enumerate(((False, 2, 0), (True, 3, 0), (True, 4, 0),
                                                   (False, 2, 1), (True, 4, 1))):
            ob = scene.add("zsphere", (c * 1.45, 0, z), turn + 180 * back, skin, kind=kind)
            ob.body_spheres.density = density
            if skin and density == 3:       # la malla ligera enseña sus caras
                ob.data.polygons.foreach_set('use_smooth', [False] * len(ob.data.polygons))
            for m in ob.data.materials:
                if m.name == "BS Piel":
                    m.diffuse_color = (.62, .19, .13, 1)
    scene.studio(1700, 1400, 7.4, (2.9, 2.9))
    scene.render(OUT / "esferas.png")


def layers():
    """Estructura, volúmenes y piel de cada cuerpo."""
    scene.reset()
    rows = len(STRUCTURES)
    for r, kind in enumerate(STRUCTURES):
        z = (rows - 1 - r) * 2
        scene.add("structure", (0, 0, z), 25, kind=kind, volumes=False)
        scene.add("structure", (1.05, 0, z), 25, kind=kind)
        scene.add("structure", (2.1, 0, z), 25, True, kind=kind)
        scene.add("structure", (3.15, 0, z), 205, True, kind=kind)
        scene.add("structure", (4.35, 0, z), -60, True, kind=kind, pose='RUN')
    scene.studio(1500, 290 * rows + 520, 5.9, (2.1, .9 + rows - 1))
    scene.render(OUT / "capas.png")


def poses():
    scene.reset()
    rows = len(FIGURES)
    for r, kind in enumerate(FIGURES):
        for c, name in enumerate(POSES):
            scene.add("hero", (c * 1.15, 0, (rows - 1 - r) * 2), 300 if name == 'RUN' else 330, True,
                      kind=kind, pose=name, own_pose=False)
    scene.studio(1600, 900, 7.1, (2.9, 1.9))
    scene.render(OUT / "poses.png")


def animals():
    scene.reset()
    columns = 5
    for n, kind in enumerate(ANIMALS):
        scene.add("animal", (n % columns * 1.6, 0, -(n // columns) * 1.75), 50, True, kind=kind)
        ob = scene.bpy.context.view_layer.objects.active
        s = 1.25 / max(ob.dimensions)
        ob.scale = (s, s, s)
    scene.studio(1600, 700, 8.0, (3.2, -.3))
    scene.render(OUT / "animales.png")


if __name__ == "__main__":
    spheres()
    layers()
    poses()
    animals()
