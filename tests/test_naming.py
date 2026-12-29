"""El proyecto usa nombres propios: nada de marcas ni términos de otros programas."""
from pathlib import Path

ROOT = Path(__file__).parents[1]
# partidos en dos para que este archivo no se delate a sí mismo
WORDS = ["z" + "sphere", "z" + "brush", "pixo" + "logic", "max" + "on", "dyna" + "mesh", "zre" + "mesher"]
FOLDERS = ("addon", "docs", "scripts", "tests", ".github")


def test_no_foreign_names():
    files = [p for f in FOLDERS for p in (ROOT / f).rglob("*")] + list(ROOT.glob("*.*"))
    for p in files:
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        text = p.name.lower()
        if p.suffix in {".py", ".md", ".toml", ".yml"}:
            text += p.read_text(encoding="utf-8").lower()
        assert not [w for w in WORDS if w in text], p.relative_to(ROOT)
