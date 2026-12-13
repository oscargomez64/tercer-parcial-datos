# Tercer Parcial
Repositorio perteneciente al examen parcial de Ingeniería de Datos I.

Oscar Ivan Gomez Ruiz - 7°C

## Requisitos

Docker y Python 3. Para levantar MongoDB (los datos se guardan en `db/`):

```bash
docker compose up -d
docker exec -it mongodb mongosh farmabajio   # abrir mongosh
```

## Sección 1

No aplica.

## Sección 2: Recetas médicas en MongoDB

Diseño, validación e indexado de la colección `recetas` de FarmaBajío. Archivos en [`Sección 2/`](Sección%202/):

- [`ejemplo.json`](Sección%202/ejemplo.json): documento de ejemplo. Paciente, médico, fecha, sucursal y medicamentos van incrustados en la receta. Cada medicamento guarda el `_id` que lo referencia en el catálogo de medicamentos.
- [`comandos.md`](Sección%202/comandos.md): creación de la colección con validador `$jsonSchema` (exige paciente y al menos un medicamento), pruebas con una receta válida y una inválida, y creación del índice `idx_paciente_fecha` con el análisis de `explain()` antes y después.
- [`generar_recetas.py`](Sección%202/generar_recetas.py): genera 10,000 recetas de prueba.

**Ejecución:**

1. En mongosh, crear la colección con el comando de `comandos.md`.
2. Cargar las recetas:
   ```bash
   cd "Sección 2"
   python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
   .venv/bin/python generar_recetas.py   # --help para ver opciones
   ```
3. En mongosh, ejecutar la búsqueda con `.explain("executionStats")`, crear el índice y repetir la búsqueda (comandos en `comandos.md`).

## Sección 3

En proceso.

## Sección 4

En proceso.
