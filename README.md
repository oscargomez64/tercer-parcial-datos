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

## Sección 3: Replica set de tres nodos

Clúster `rs0` con tres nodos (`mongo1`, `mongo2`, `mongo3`) definido en [`docker-compose.yml`](docker-compose.yml). El healthcheck de `mongo1` inicializa el replica set con `mongo1` como nodo preferido (prioridad 2; los demás, 1). Comandos y salidas en [`Sección 3/comandos.md`](Sección%203/comandos.md).

**Ejecución y resultados:**

1. `docker compose up -d` y, tras 10 a 30 segundos, revisar el estado de los nodos:
   ```bash
   docker exec -it mongo1 mongosh --eval "rs.status().members.map(m => ({name: m.name, stateStr: m.stateStr}))"
   ```
   `mongo1` aparece como `PRIMARY` y los otros dos como `SECONDARY`.
2. **Replicación:** las recetas insertadas en `mongo1` se pueden consultar desde `mongo2` y `mongo3`.
3. **Caída del primario:** con `docker compose down mongo1`, en unos 10 segundos `mongo2` es elegido primario. Al volver a iniciar `mongo1`, este recupera el rol de primario por tener mayor prioridad.
4. **Caída de dos nodos:** el nodo restante no tiene mayoría para elegir un primario y queda como secundario: se puede leer, pero no escribir.

## Sección 4

En proceso.
