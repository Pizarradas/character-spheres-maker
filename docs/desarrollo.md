# Desarrollo

## Preparar el entorno

Necesitas Python 3.11 o posterior.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS y Linux
pip install -e ".[dev]"
```

## Probar

```bash
ruff check .
python -m pytest
```

Sin el paquete `bpy`, las pruebas de Blender se omiten y el resto funciona. Para ejecutarlas todas hace falta la versión de Python que use ese `bpy`. Con Blender 5.2 es Python 3.13:

```bash
pip install bpy==5.2.3
```

| Archivo | Qué comprueba |
| --- | --- |
| `test_architecture.py` | Que las capas no se mezclen |
| `test_core.py` | Edición del árbol y malla cerrada |
| `test_adaptive.py` | Piel ligera, relleno y cuencas |
| `test_review.py` | Avisos sobre la estructura |
| `test_anatomy.py` | Articulaciones, poses, proporciones y piezas |
| `test_catalog.py` | Cada figura del catálogo |
| `test_carry.py` | Localizar cada punto en la figura anterior, pliegue y huecos por piezas |
| `test_hands.py` | Proporciones y limpieza de la mano |
| `test_update.py` | Actualizar una malla sin perder lo pintado ni lo esculpido |
| `test_blender.py` | El flujo completo dentro de Blender |

Lo que no cubren: arrastrar con el ratón, los atajos y el aspecto de los paneles. Pruébalo a mano antes de publicar.

## Generar archivos

Todo va a `outputs/`, que no se sube a Git.

| Orden | Resultado |
| --- | --- |
| `python scripts/build.py` | Paquete instalable en `outputs/releases` |
| `blender --background --factory-startup --python scripts/render_previews.py` | Imágenes en `outputs/renders` |
| `blender --background --factory-startup --python scripts/make_scenes.py` | Escenas en `outputs/scenes` |

Si `blender` no está en la ruta del sistema, usa la ruta completa a `blender.exe`. Para actualizar las imágenes de la documentación, copia las de `outputs/renders` en `docs/images`.

## Probar un cambio en Blender

```bash
python scripts/build.py
blender --command extension install-file --repo user_default --enable outputs/releases/body_spheres-0.9.0.zip
```

Reinicia Blender después.

## Publicar una versión

1. Cambia la versión en `pyproject.toml`, `blender_manifest.toml` y `__init__.py`.
2. Añade la entrada en `CHANGELOG.md`.
3. Comprueba que coinciden con `python scripts/build.py --check`.
4. Crea la etiqueta y súbela. GitHub Actions publica el paquete en Releases.

```bash
git tag v0.9.0
git push origin v0.9.0
```

Se usa [versionado semántico](https://semver.org/lang/es/). Un cambio que impida editar figuras guardadas exige subir la versión mayor.
