# Contribuir

1. Abre una incidencia si el cambio es grande, para acordar el enfoque.
2. Crea una rama desde `main`.
3. Ejecuta `ruff check .` y `python -m pytest`.
4. Describe el cambio en `CHANGELOG.md` si lo nota quien usa el complemento.

## Criterios

- Respeta las [capas](docs/arquitectura.md): los cálculos van en `core` o `anatomy`, nunca en un operador.
- No renombres propiedades guardadas en los archivos `.blend`.
- La interfaz y los comentarios están en español. Escribe textos cortos y sin jerga.
- No subas imágenes de referencia ni modelos de terceros.
