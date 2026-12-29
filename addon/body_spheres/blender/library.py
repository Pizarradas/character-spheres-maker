# SPDX-License-Identifier: GPL-3.0-or-later
"""Biblioteca de piezas y figuras del usuario."""
import os

import bpy

from ..anatomy import storage

_cache = None


def library_dir(create=False):
    pkg = __package__.rpartition(".")[0]       # el paquete del complemento
    if pkg.startswith("bl_ext."):
        return bpy.utils.extension_path_user(pkg, path="biblioteca", create=create)
    return bpy.utils.user_resource('DATAFILES', path="body_spheres", create=create)


def library(refresh=False):
    """[(archivo, nombre, 'part'|'figure', etiqueta)]"""
    global _cache
    if _cache is None or refresh:
        _cache = []
        d = library_dir()
        for f in sorted(os.listdir(d)) if d and os.path.isdir(d) else []:
            if f.endswith(".json"):
                try:
                    x = storage.read_file(os.path.join(d, f))
                    _cache.append((f, x.get('name', f[:-5]), x['kind'], x.get('tag', '')))
                except (OSError, ValueError, KeyError, TypeError):
                    continue
    return _cache
