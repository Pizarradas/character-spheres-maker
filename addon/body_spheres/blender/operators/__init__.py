# SPDX-License-Identifier: GPL-3.0-or-later
"""Operadores, agrupados por tarea."""
from . import convert, create, head, pieces, shape, volumes

CLASSES = (*create.CLASSES, *shape.CLASSES, *pieces.CLASSES, *volumes.CLASSES,
           *head.CLASSES, *convert.CLASSES)
