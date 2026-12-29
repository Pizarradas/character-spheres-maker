import importlib.util

import numpy as np
import pytest


def pytest_collection_modifyitems(items):
    if importlib.util.find_spec("bpy"):
        return
    skip = pytest.mark.skip(reason="necesita el paquete bpy")
    for item in items:
        if "blender" in item.keywords:
            item.add_marker(skip)


@pytest.fixture
def lengths():
    """Longitud de cada tramo: ninguna pose debe cambiarla."""
    def measure(tree):
        return np.array([np.linalg.norm(tree.direction(i)) if tree.P[i] >= 0 else 0
                         for i in range(len(tree))])
    return measure
