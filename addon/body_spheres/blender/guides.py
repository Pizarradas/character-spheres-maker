# SPDX-License-Identifier: GPL-3.0-or-later
"""Guía de cabezas sobre la figura."""
import blf
import bpy
import gpu
from bpy_extras import view3d_utils as v3d
from gpu_extras.batch import batch_for_shader
from mathutils import Vector

from ..anatomy import proportions
from .figure import is_spheres, load_tree


def _guide_lines():
    """(ob, [(z, texto, destacada)], x izquierda, x derecha) o None."""
    ob = bpy.context.object
    if not is_spheres(ob) or not ob.body_spheres.guide or ob.hide_get():
        return None
    t = load_tree(ob)
    h = proportions.head_height(t)
    if h <= 0:
        return None
    lo, hi = t.bounds()
    n = (hi[2] - lo[2]) / h
    out = []
    for k in range(int(n + .15) + 1):
        text = str(k)
        if 6.8 <= n <= 9 and k < 4:     # más abajo mandan las fracciones
            text += "  " + ("Coronilla", "Barbilla", "Pecho", "Ombligo")[k]
        out.append((hi[2] - k * h, text, False))
    out.append(((hi[2] + lo[2]) / 2, "Mitad: pubis", True))
    w = max((hi[2] - lo[2]) * .30, (hi[0] - lo[0]) * .55)
    return ob, out, w, n, hi[2]


def draw_guide():
    g = _guide_lines()
    if g is None:
        return
    ob, lines, w, _, _ = g
    sh = gpu.shader.from_builtin('POLYLINE_UNIFORM_COLOR')
    gpu.state.blend_set('ALPHA')
    gpu.state.depth_test_set('LESS_EQUAL')
    right = bpy.context.region_data.view_rotation @ Vector((1, 0, 0))
    right.z = 0
    right = right.normalized() if right.length > 1e-3 else Vector((1, 0, 0))
    k = ob.matrix_world.to_scale().x
    for strong in (False, True):
        pts = []
        for z, _, s in lines:
            if s == strong:
                c = ob.matrix_world @ Vector((0, 0, z))
                pts += [c - right * w * k, c + right * w * k]
        sh.bind()
        sh.uniform_float("viewportSize", gpu.state.viewport_get()[2:])
        sh.uniform_float("lineWidth", 2.5 if strong else 1.2)
        sh.uniform_float("color", (1, .75, .2, .95) if strong else (.55, .8, 1, .7))
        batch_for_shader(sh, 'LINES', {"pos": pts}).draw(sh)
    gpu.state.depth_test_set('NONE')
    gpu.state.blend_set('NONE')


def draw_guide_text():
    g = _guide_lines()
    if g is None:
        return
    ob, lines, w, n, top = g
    ctx = bpy.context
    right = ctx.region_data.view_rotation @ Vector((1, 0, 0))
    right.z = 0
    right = right.normalized() if right.length > 1e-3 else Vector((1, 0, 0))
    k, ui = ob.matrix_world.to_scale().x, ctx.preferences.system.ui_scale
    label = f"{n:.1f} cabezas".replace(".", ",")
    for z, text, strong in lines + [(top + .02 * n * .1, label, True)]:
        p = v3d.location_3d_to_region_2d(
            ctx.region, ctx.region_data,
            ob.matrix_world @ Vector((0, 0, z)) + right * w * k)
        if p is None:
            continue
        up = 14 * ui if text == label else -4 * ui
        blf.size(0, 12 * ui)
        blf.color(0, *((1, .75, .2, 1) if strong else (.7, .88, 1, 1)))
        blf.position(0, p.x + 6 * ui, p.y + up, 0)
        blf.draw(0, text)


_guide_handles = []


def add_guide():
    add = bpy.types.SpaceView3D.draw_handler_add
    _guide_handles[:] = [add(draw_guide, (), 'WINDOW', 'POST_VIEW'),
                         add(draw_guide_text, (), 'WINDOW', 'POST_PIXEL')]


def remove_guide():
    for h in _guide_handles:
        bpy.types.SpaceView3D.draw_handler_remove(h, 'WINDOW')
    _guide_handles.clear()
