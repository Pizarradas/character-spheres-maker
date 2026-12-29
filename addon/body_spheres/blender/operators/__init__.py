# SPDX-License-Identifier: MIT
"""Operadores, agrupados por tarea."""
from . import convert, create, head, pieces, shape, volumes

CLASSES = (*create.CLASSES, *shape.CLASSES, *pieces.CLASSES, *volumes.CLASSES,
           *head.CLASSES, *convert.CLASSES)
