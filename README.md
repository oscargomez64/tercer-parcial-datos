# Tercer Parcial
Repositorio perteneciente al examen parcial de Ingeniería de Datos I.

Oscar Ivan Gomez Ruiz - 7°C

## Requisitos

Docker y Python 3. Cada sección tiene su propio `docker-compose.yml` y se levanta desde su carpeta:

```bash
cd "Sección N"
docker compose up -d     # levantar
docker compose down      # apagar antes de pasar a otra sección
```

Todas las secciones publican MongoDB en el puerto 27017, así que solo puede estar levantada una a la vez.

## Sección 1

No aplica.

## Sección 2: Recetas médicas en MongoDB

Diseño, validación e indexado de la colección `recetas` de FarmaBajío. Un solo nodo (`mongodb`); sus datos se guardan en `Sección 2/db/`. Archivos en [`Sección 2/`](Sección%202/):

- [`ejemplo.json`](Sección%202/ejemplo.json): documento de ejemplo. Paciente, médico, fecha, sucursal y medicamentos van incrustados en la receta. Cada medicamento guarda el `_id` que lo referencia en el catálogo de medicamentos.
- [`comandos.md`](Sección%202/comandos.md): creación de la colección con validador `$jsonSchema` (exige paciente y al menos un medicamento), pruebas con una receta válida y una inválida, y creación del índice `idx_paciente_fecha` con el análisis de `explain()` antes y después.
- [`generar_recetas.py`](Sección%202/generar_recetas.py): genera 10,000 recetas de prueba.

**Ejecución:**

1. Desde `Sección 2/`, `docker compose up -d`. Abrir mongosh con `docker exec -it mongodb mongosh farmabajio` y crear la colección con el comando de `comandos.md`.
2. Cargar las recetas:
   ```bash
   python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
   .venv/bin/python generar_recetas.py   # --help para ver opciones
   ```
3. En mongosh, ejecutar la búsqueda con `.explain("executionStats")`, crear el índice y repetir la búsqueda (comandos en `comandos.md`).

## Sección 3: Replica set de tres nodos

Clúster `rs0` con tres nodos (`mongo1`, `mongo2`, `mongo3`) definido en [`Sección 3/docker-compose.yml`](Sección%203/docker-compose.yml). El healthcheck de `mongo1` inicializa el replica set con `mongo1` como nodo preferido (prioridad 2; los demás, 1). Comandos y salidas en [`Sección 3/comandos.md`](Sección%203/comandos.md).

**Ejecución y resultados:**

1. Desde `Sección 3/`, `docker compose up -d` y, tras 10 a 30 segundos, revisar el estado de los nodos:
   ```bash
   docker exec -it mongo1 mongosh --eval "rs.status().members.map(m => ({name: m.name, stateStr: m.stateStr}))"
   ```
   `mongo1` aparece como `PRIMARY` y los otros dos como `SECONDARY`.
2. **Replicación:** las recetas insertadas en `mongo1` se pueden consultar desde `mongo2` y `mongo3`.
3. **Caída del primario:** con `docker compose down mongo1`, en unos 10 segundos `mongo2` es elegido primario. Al volver a iniciar `mongo1`, este recupera el rol de primario por tener mayor prioridad.
4. **Caída de dos nodos:** el nodo restante no tiene mayoría para elegir un primario y queda como secundario: se puede leer, pero no escribir.

## Sección 4: Clúster fragmentado (sharding)

Clúster con un servidor de configuración (`mongo-configsvr`), dos shards (`mongo-shard1` y `mongo-shard2`) y un router (`mongo-router`). Cada shard guarda una parte distinta de los datos: a diferencia del replica set de la Sección 3, los documentos no se copian, se reparten. Archivos en [`Sección 4/`](Sección%204/):

- [`docker-compose.yml`](Sección%204/docker-compose.yml): definición del clúster.
- [`comandos.md`](Sección%204/comandos.md): inicialización de cada componente, creación de la colección `ventas` y análisis de búsquedas con `explain()`.
- [`ejemplo.json`](Sección%204/ejemplo.json): documento de ejemplo de una venta (folio, sucursal, fecha, cliente y total).
- [`generar_ventas.py`](Sección%204/generar_ventas.py): genera 50,000 ventas de prueba a través del router.

**Ejecución y resultados:**

1. Desde `Sección 4/`, `docker compose up -d` e inicializar el config server, los shards y el router (comandos `rs.initiate()` y `sh.addShard()` en `comandos.md`). `listShards` muestra `rs-shard1` y `rs-shard2`.
2. En el router, crear la colección vacía y fragmentarla con `folio` como shard key. Se usa *hash* porque el folio es un `ObjectId` y crece con el tiempo; con una shard key por rango, todas las ventas nuevas caerían en el mismo shard.
   ```javascript
   use farmabajio
   db.createCollection('ventas')
   sh.shardCollection("farmabajio.ventas", { folio: "hashed" })
   ```
3. Cargar las ventas:
   ```bash
   python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
   .venv/bin/python generar_ventas.py   # --help para ver opciones
   ```
   `db.ventas.getShardDistribution()` muestra un reparto de ~50 % por shard (25,159 y 24,841 documentos).
4. **Búsquedas:** buscar por `folio` va a un solo shard (`SINGLE_SHARD`), porque es la shard key. Buscar por `sucursal` consulta todos los shards y une los resultados (`SHARD_MERGE`), porque ese campo no forma parte de la shard key.
