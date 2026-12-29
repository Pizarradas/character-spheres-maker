# SPDX-License-Identifier: MIT
"""Alta y baja del complemento en Blender."""
import bpy
from bpy.app.handlers import persistent
from bpy.props import PointerProperty

from . import editor, guides, operators, panels, properties

CLASSES = (*properties.CLASSES, *operators.CLASSES, *editor.CLASSES, *panels.CLASSES)


@persistent
def _on_load(*_):
    editor.clear_handles()
    for w in bpy.data.window_managers:
        w.body_spheres.editing = ""
        w.body_spheres.silhouette = False


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Object.body_spheres = PointerProperty(type=properties.BSObject)
    bpy.types.WindowManager.body_spheres = PointerProperty(type=properties.BSWindow)
    bpy.types.VIEW3D_MT_mesh_add.append(panels.menu)
    bpy.app.handlers.load_post.append(_on_load)
    if not bpy.app.background:
        guides.add_guide()


def unregister():
    editor.clear_handles()
    guides.remove_guide()
    bpy.app.handlers.load_post.remove(_on_load)
    bpy.types.VIEW3D_MT_mesh_add.remove(panels.menu)
    del bpy.types.WindowManager.body_spheres
    del bpy.types.Object.body_spheres
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
