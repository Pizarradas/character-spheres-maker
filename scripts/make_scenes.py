"""Genera escenas de ejemplo editables en outputs/scenes.

    blender --background --factory-startup --python scripts/make_scenes.py

Usa la misma versión de Blender con la que vayas a abrirlas.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import _scene as scene  # noqa: E402
from body_spheres.catalog.animals import ANIMALS  # noqa: E402
from body_spheres.catalog.mannequins import FIGURES  # noqa: E402
from body_spheres.catalog.structures import STRUCTURES  # noqa: E402
from body_spheres.catalog.zspheres import FIGURES as SPHERES  # noqa: E402

OUT = scene.ROOT / "outputs" / "scenes"


def save(name):
    OUT.mkdir(parents=True, exist_ok=True)
    bpy = scene.bpy
    bpy.context.preferences.filepaths.save_version = 0
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.clip_start = .01
                area.spaces.active.shading.color_type = 'MATERIAL'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / name), compress=True)
    print("Escena:", name)


def spheres():
    """Cada figura de esferas en tres pasos: esferas, malla ligera y piel."""
    scene.reset()
    for c, (kind, (name, _)) in enumerate(SPHERES.items()):
        for r, (label, skin, density) in enumerate((("1 esferas", False, 2), ("2 malla", True, 2),
                                                    ("3 piel", True, 3))):
            ob = scene.add("zsphere", (0, 0, 0), 0, skin, f"{name} {label}", kind=kind,
                           height=1.75 if kind in ('WOMAN', 'MAN') else 1.3)
            ob.body_spheres.density = density
            size = max(ob.dimensions.x, 1)
            ob.location = (c * 2.3, -r * 1.9, 0) if size < 2.2 else (c * 2.3 + 1, -r * 2.6, 0)
    save("figuras_de_esferas.blend")


def structures():
    scene.reset()
    for r, (kind, spec) in enumerate(STRUCTURES.items()):
        for c, (label, volumes, skin) in enumerate((("1 estructura", False, False),
                                                    ("2 volúmenes", True, False), ("3 piel", True, True))):
            scene.add("structure", (c * 1.05 - 1.05, r * 1.4, 0), 0, skin, f"{spec['name']} {label}",
                      kind=kind, volumes=volumes)
    save("cuerpos_estructurados.blend")


def mannequins():
    scene.reset()
    for c, kind in enumerate(FIGURES):
        scene.add("hero", (c * 1.2, 0, 0), 0, True, kind=kind)
    save("maniquies.blend")


def animals():
    scene.reset()
    for c, kind in enumerate(ANIMALS):
        scene.add("animal", (c * 2, 0, 0), kind=kind)
    save("animales.blend")


if __name__ == "__main__":
    spheres()
    structures()
    mannequins()
    animals()
