# SPDX-License-Identifier: GPL-3.0-or-later
"""Colores de la vista."""
import bpy


def group_colors(g):
    """Color de cada grupo, distinto del de los grupos que le siguen."""
    return GROUP_MAT + (g * 3) % GROUP_N


def _material(name, color):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*color, 1)
        m.roughness = 0.6
    return m


COLORS = (("BS Esfera", (.62, .20, .12)), ("BS Tramo", (.80, .55, .42)),
          ("BS Piel", (.72, .68, .64)), ("BS Volumen", (.16, .50, .55)),
          ("BS Hundido", (.16, .18, .34)), ("BS Pieza", (.93, .90, .84)),
          ("BS Grupo 1", (.83, .47, .30)), ("BS Grupo 2", (.90, .74, .38)),
          ("BS Grupo 3", (.45, .66, .47)), ("BS Grupo 4", (.36, .60, .68)),
          ("BS Grupo 5", (.46, .47, .72)), ("BS Grupo 6", (.73, .47, .66)),
          ("BS Grupo 7", (.60, .62, .60)), ("BS Articulación", (.96, .58, .08)),
          ("BS Esfera clave", (.72, .22, .14)), ("BS Enlace claro", (.44, .12, .075)),
          ("BS Enlace oscuro", (.22, .06, .04)))


GROUP_MAT, GROUP_N, JOINT_MAT = 6, 7, 13


def ensure_materials(me):
    for n, c in COLORS[len(me.materials):]:
        me.materials.append(_material(n, c))
