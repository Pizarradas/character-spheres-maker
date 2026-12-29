"""Utilidades comunes de los scripts que usan Blender."""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "addon"))

import body_spheres  # noqa: E402
import bpy  # noqa: E402

OPS = bpy.ops.body_spheres


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if not hasattr(bpy.types.Object, "body_spheres"):
        body_spheres.register()


def add(op, at=(0, 0, 0), turn=0, skin=False, name=None, **options):
    """Crea una figura con un operador del complemento y la coloca."""
    getattr(OPS, op)(**options)
    ob = bpy.context.view_layer.objects.active
    ob.location = at
    ob.rotation_euler.z = math.radians(turn)
    ob.body_spheres.show_skin = skin
    if name:
        ob.name = name
    return ob


def studio(width, height, scale, center, samples=48):
    """Cámara frontal, dos luces y los colores de la vista."""
    scene = bpy.context.scene
    camera = bpy.data.objects.new("Cámara", bpy.data.cameras.new("Cámara"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = scale
    camera.location = (center[0], -30, center[1])
    camera.rotation_euler.x = math.radians(90)
    for energy, angles in ((3, (.8, -.6, 0)), (1.5, (1, .9, 0))):
        sun = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", 'SUN'))
        sun.data.energy = energy
        sun.rotation_euler = angles
        scene.collection.objects.link(sun)
    for m in bpy.data.materials:
        m.use_nodes = True
        shader = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        shader.inputs["Base Color"].default_value = m.diffuse_color
        shader.inputs["Roughness"].default_value = .6
    scene.world = bpy.data.worlds.new("Fondo")
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.view_settings.view_transform = 'Standard'
    scene.render.resolution_x, scene.render.resolution_y = width, height


def render(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print("Imagen:", path.name)
