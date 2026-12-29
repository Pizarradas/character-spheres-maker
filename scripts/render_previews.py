"""Genera las imágenes del catálogo en outputs/renders.

    blender --background --factory-startup --python scripts/render_previews.py
"""
import sys
from math import radians
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import _scene as scene  # noqa: E402
from body_spheres.anatomy.poses import POSES  # noqa: E402
from body_spheres.catalog.animals import ANIMALS  # noqa: E402
from body_spheres.catalog.characters import SPECIES  # noqa: E402
from mathutils import Matrix  # noqa: E402

OUT = scene.ROOT / "outputs" / "renders"


def spheres():
    """De las esferas a la malla ligera y a la piel."""
    scene.reset()
    for r, kind in enumerate(("WOMAN", "MAN", "BEAST")):
        z, turn = (2 - r) * 2, 32 if kind == "BEAST" else 22
        for c, (skin, density, back) in enumerate(((False, 2, 0), (True, 3, 0), (True, 4, 0),
                                                   (False, 2, 1), (True, 4, 1))):
            ob = scene.add("figure", (c * 1.45, 0, z), turn + 180 * back, skin, kind=kind)
            ob.body_spheres.density = density
            if skin and density == 3:       # la malla ligera enseña sus caras
                ob.data.polygons.foreach_set('use_smooth', [False] * len(ob.data.polygons))
    clay()
    scene.studio(1700, 1400, 7.4, (2.9, 2.9))
    scene.render(OUT / "esferas.png")


def clay():
    """Todas las pieles del mismo color que en la imagen principal."""
    for m in scene.bpy.data.materials:
        if m.name.startswith("BS Piel"):
            m.diffuse_color = (.62, .19, .13, 1)


def characters():
    """Cada personaje estilizado en esferas y en piel."""
    scene.reset()
    for n, kind in enumerate(SPECIES):
        for skin in (False, True):
            scene.add("character", (n % 5 * 1.95 + skin * .95, 0, -(n // 5) * 1.85), 28, skin, species=kind)
    clay()
    scene.studio(1700, 720, 10.2, (4.35, -.15))
    scene.render(OUT / "personajes.png")


def poses():
    """Las seis poses en los tres personajes de esferas."""
    scene.reset()
    for r, kind in enumerate(("WOMAN", "MAN", "BEAST")):
        for c, name in enumerate(POSES):
            turn = 300 if name == 'RUN' else 330
            scene.add("figure", (c * 1.45, 0, (2 - r) * 2), turn, True, kind=kind, pose=name)
    clay()
    scene.studio(1700, 1330, 8.8, (3.55, 2.95))
    scene.render(OUT / "poses.png")


def animals():
    """Cada animal en esferas y, debajo, en piel."""
    scene.reset()
    for n, kind in enumerate(ANIMALS):
        for skin in (False, True):
            ob = scene.add("figure", (n % 4 * 1.75, 0, -(n // 4) * 2.75 - skin * 1.3), 0, skin, kind=kind)
            # algo desde arriba, para que se vean las alas y las curvas
            tilt = Matrix.Rotation(radians(24), 3, 'X') @ Matrix.Rotation(radians(50), 3, 'Z')
            ob.rotation_euler = tilt.to_euler()
            s = 1.35 / max(ob.dimensions)
            ob.scale = (s, s, s)
    clay()
    scene.studio(1700, 1330, 7.0, (2.62, -1.55))
    scene.render(OUT / "animales.png")


def mannequins():
    """Musa y Titán: esferas, piel de frente y de espaldas."""
    scene.reset()
    for n, (kind, back) in enumerate((("MUSE", 210), ("TITAN", 205))):
        for c, (turn, skin) in enumerate(((330, False), (330, True), (back, True))):
            scene.add("hero", (n * 3 + c, 0, 0), turn, skin, kind=kind)
    clay()
    scene.studio(1700, 640, 6.0, (2.5, .92))
    scene.render(OUT / "maniquies.png")


if __name__ == "__main__":
    spheres()
    characters()
    poses()
    animals()
    mannequins()
