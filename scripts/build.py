"""Empaqueta el complemento en outputs/releases, listo para instalar en Blender.

    python scripts/build.py            # crea el zip
    python scripts/build.py --check    # solo comprueba que las versiones coinciden
"""
import ast
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / "addon" / "body_spheres"


def versions():
    """La versión se declara en cuatro sitios que piden herramientas distintas."""
    manifest = tomllib.loads((ADDON / "blender_manifest.toml").read_text(encoding="utf-8"))
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    tree = ast.parse((ADDON / "__init__.py").read_text(encoding="utf-8"))
    info = next(ast.literal_eval(n.value) for n in tree.body
                if isinstance(n, ast.Assign) and n.targets[0].id == "bl_info")
    log = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    first = next(line for line in log.splitlines() if line.startswith("## ["))
    return {
        "blender_manifest.toml": manifest["version"],
        "pyproject.toml": project["project"]["version"],
        "__init__.py": ".".join(map(str, info["version"])),
        "CHANGELOG.md": first.split("[")[1].split("]")[0],
    }


def main():
    found = versions()
    if len(set(found.values())) != 1:
        sys.exit("Las versiones no coinciden:\n" + "\n".join(f"  {k}: {v}" for k, v in found.items()))
    version = found["pyproject.toml"]
    if "--check" in sys.argv:
        print(f"Versión {version} en todos los archivos")
        return
    out = ROOT / "outputs" / "releases" / f"body_spheres-{version}.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in ADDON.rglob("*") if p.suffix in {".py", ".toml"})
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(ROOT / "LICENSE", "LICENSE")
        for p in files:
            z.write(p, p.relative_to(ADDON).as_posix())
    print(f"{out.relative_to(ROOT).as_posix()} ({len(files)} archivos, {out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
