# SPDX-License-Identifier: GPL-3.0-or-later
"""Motor: árbol de esferas y generación de malla. Solo numpy, sin Blender."""
from .adaptive import adaptive_mesh
from .mannequin import mannequin_mesh
from .pieces import face_groups, pieces_mesh
from .spheres import chain_mesh, spheres_mesh
from .surface import bad_edges, clean_skin, skin_mesh
from .tree import Tree

__all__ = ["Tree", "adaptive_mesh", "bad_edges", "chain_mesh", "clean_skin", "face_groups",
           "mannequin_mesh", "pieces_mesh", "skin_mesh", "spheres_mesh"]
