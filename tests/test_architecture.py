"""Las dependencias van siempre hacia dentro: blender → catalog → anatomy → core."""
import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1] / "addon" / "body_spheres"
LAYERS = ["core", "anatomy", "catalog", "blender"]
MODULES = [p for layer in LAYERS for p in (ROOT / layer).rglob("*.py")]


def imports(path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            for a in node.names:
                yield 0, a.name
        elif isinstance(node, ast.ImportFrom):
            yield node.level, node.module or ""


@pytest.mark.parametrize("path", MODULES, ids=lambda p: str(p.relative_to(ROOT)))
def test_layer_dependencies(path):
    parts = path.relative_to(ROOT).parts
    own = LAYERS.index(parts[0])
    for level, name in imports(path):
        top = name.split(".")[0]
        if level == 0:
            if parts[0] != "blender":
                assert top not in {"bpy", "bmesh", "mathutils", "gpu", "blf"}, name
        elif level == len(parts) and top in LAYERS:
            assert LAYERS.index(top) <= own, f"{parts[0]} no puede importar {top}"
