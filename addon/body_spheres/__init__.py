# SPDX-License-Identifier: GPL-3.0-or-later
"""Body Spheres: personajes a partir de esferas, dentro de Blender.

Capas, de dentro afuera: `core` (motor), `anatomy` (conocimiento del cuerpo),
`catalog` (figuras incluidas) y `blender` (interfaz). Cada una solo conoce a
las anteriores."""
bl_info = {
    "name": "Body Spheres",
    "author": "Jose",
    "version": (0, 10, 0),
    "blender": (4, 2, 0),
    "location": "Vista 3D > Barra lateral (N) > Body Spheres",
    "description": "Bloquea cuerpos con esferas, piezas y proporciones",
    "category": "Mesh",
}

try:
    import bpy
except ImportError:     # las capas sin interfaz se pueden usar y probar solas
    bpy = None

if bpy is not None:
    from .blender.registration import register, unregister  # noqa: F401
