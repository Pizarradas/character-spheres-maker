# SPDX-License-Identifier: GPL-3.0-or-later
"""Base común de los operadores."""
from ...anatomy import proportions
from ..figure import is_spheres

TYPE_ITEMS = [(k, v[0], v[1]) for k, v in proportions.TYPES.items()]


class Base:
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return is_spheres(context.object) and context.mode == 'OBJECT'
