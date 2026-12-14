## Creación del cluster con config, shards y mongos

Reconfiguramos el archivo Compose con la siguiente estructura:

```yaml
services:
  configsvr:
    image: mongo:7.0.48-jammy
    container_name: mongo-configsvr
    command: mongod --configsvr --replSet rs-config --port 27017 --bind_ip_all
    volumes:
      - "configsvr_data:/data/db"
    networks:
      - mongo-shard-net
    restart: unless-stopped
  
  shard1:
    image: mongo:7.0.48-jammy
    container_name: mongo-shard1
    command: mongod --shardsvr --replSet rs-shard1 --port 27017 --bind_ip_all
    volumes:
      - "shard1_data:/data/db"
    networks:
      - mongo-shard-net
    restart: unless-stopped

  shard2:
    image: mongo:7.0.48-jammy
    container_name: mongo-shard2
    command: mongod --shardsvr --replSet rs-shard2 --port 27017 --bind_ip_all
    volumes:
      - "shard2_data:/data/db"
    networks:
      - mongo-shard-net
    restart: unless-stopped
  
  mongos:
    image: mongo:7.0.48-jammy
    container_name: mongo-router
    depends_on:
      - configsvr
      - shard1
      - shard2
    command: mongos --configdb rs-config/configsvr:27017 --port 27017 --bind_ip_all
    ports:
      - 27017:27017
    networks:
      - mongo-shard-net
    restart: unless-stopped

volumes:
  configsvr_data:
  shard1_data:
  shard2_data:

networks:
  mongo-shard-net:
    driver: bridge

```

Levantamos los contenedores con `docker compose up -d` y luego inicializamos cada contenedor con su respectivo rol.

### Inicializar Config server
```bash
docker exec -it mongo-configsvr mongosh --eval 'rs.initiate({_id: "rs-config", configsvr: true, members: [{_id: 0, host: "configsvr:27017"}]})'
```

### Inicializar Shards
```bash
# Shard 1
docker exec -it mongo-shard1 mongosh --eval 'rs.initiate({_id: "rs-shard1", members: [{_id: 0, host: "shard1:27017"}]})'

# Shard 2
docker exec -it mongo-shard2 mongosh --eval 'rs.initiate({_id: "rs-shard2", members: [{_id: 0, host: "shard2:27017"}]})'
```

### Inicializar Router (mongos)
```bash
# Esperar aproximadamente 10 segundos después de inicializar los shards para ejecutar el siguiente comando
docker exec -it mongo-router mongosh --eval 'sh.addShard("rs-shard1/shard1:27017"); sh.addShard("rs-shard2/shard2:27017");'
```

### Verificacion de Shards
```bash
docker exec -it mongo-router mongosh --eval "db.adminCommand({ listShards: 1 })"
```

Salida esperada:
```javascript
{
  shards: [
    {
      _id: 'rs-shard1',
      host: 'rs-shard1/shard1:27017',
      state: 1,
      topologyTime: Timestamp({ t: 1797211220, i: 2 })
    },
    {
      _id: 'rs-shard2',
      host: 'rs-shard2/shard2:27017',
      state: 1,
      topologyTime: Timestamp({ t: 1797211220, i: 6 })
    }
  ],
  ok: 1,
  '$clusterTime': {
    clusterTime: Timestamp({ t: 1797211349, i: 1 }),
    signature: {
      hash: Binary.createFromBase64('AAAAAAAAAAAAAAAAAAAAAAAAAAA=', 0),
      keyId: Long('0')
    }
  },
  operationTime: Timestamp({ t: 1797211349, i: 1 })
}
```

#### ¿Para qué sirve cada shard?

Tanto el shard 1 (rs-shard1) como el shard 2 (rs-shard2) guardan un subconjunto de documentos, sin repetirse entre ellos. Los shards están diseñados para carga distribuída entre servidores, a diferencia de un replica set que, como su nombre lo dice, hace una replica de los datos para mejorar la tolerancia a fallos.

## Colección de ventas

Creamos la base de datos 'farmabajio' y la colección 'ventas' a través del contenedor router.

```javascript
use farmabajio
db.createCollection('ventas')
```

Después, asignamos `folio` como shard key:

```javascript
sh.shardCollection("farmabajio.ventas", { folio: "hashed" })
```

Ejecutamos el script en Python

```bash
python generar_ventas.py
```

Nos debe dar una salida similar a la siguente:
```log
farmabajio.ventas ya está fragmentada.
   50000/50000 ventas insertadas
Listo: 50000 ventas insertadas (total en la colección: 50000)
  rs-shard1: 25159 documentos
  rs-shard2: 24841 documentos
```

En el contenedor de router, verificamos los documentos insertados en cada shard:

```javascript
db.ventas.getShardDistribution()
```

Nos debe salir una salida similar a la siguiente:

```javascript
Shard rs-shard1 at rs-shard1/shard1:27017
{
  data: '2.97MiB',
  docs: 25159,
  chunks: 2,
  'estimated data per chunk': '1.48MiB',
  'estimated docs per chunk': 12579
}
---
Shard rs-shard2 at rs-shard2/shard2:27017
{
  data: '2.93MiB',
  docs: 24841,
  chunks: 2,
  'estimated data per chunk': '1.46MiB',
  'estimated docs per chunk': 12420
}
---
Totals
{
  data: '5.9MiB',
  docs: 50000,
  chunks: 4,
  'Shard rs-shard1': [
    '50.31 % data',
    '50.31 % docs in cluster',
    '123B avg obj size on shard'
  ],
  'Shard rs-shard2': [
    '49.68 % data',
    '49.68 % docs in cluster',
    '123B avg obj size on shard'
  ]
}
```

En este caso, comprobamos que Shard 1 guardó 25,159 documentos, y Shard 2 guardó 24,841 documentos.

## Busqueda entre shards

### Búsqueda por folio

Si buscamos una venta por su folio y obtenemos las estadísticas de búsqueda:

```javascript
db.ventas.find({ folio: ObjectId('6b1f5b4e7028076bcdaa8418') }).explain("executionStats")
```

Obtenemos lo siguiente:

```javascript
{
  queryPlanner: {
    mongosPlannerVersion: 1,
    winningPlan: {
      stage: 'SINGLE_SHARD',
      shards: [
        {
          shardName: 'rs-shard2',
          connectionString: 'rs-shard2/shard2:27017',
          serverInfo: {
            host: '73cf45a1b642',
            port: 27017,
            version: '7.0.48',
            gitVersion: '6937736f0539a5d4c8edb2970255b9369cb385a5'
          },
          namespace: 'farmabajio.ventas',
          indexFilterSet: false,
          parsedQuery: { folio: { '$eq': ObjectId('6b1f5b4e7028076bcdaa8418') } },
          queryHash: 'E9EAFA90',
          planCacheKey: '2113B1ED',
          optimizationTimeMillis: 0,
          maxIndexedOrSolutionsReached: false,
          maxIndexedAndSolutionsReached: false,
          maxScansToExplodeReached: false,
          winningPlan: {
            stage: 'FETCH',
            filter: { folio: { '$eq': ObjectId('6b1f5b4e7028076bcdaa8418') } },
            inputStage: {
              stage: 'IXSCAN',
              keyPattern: { folio: 'hashed' },
              indexName: 'folio_hashed',
              isMultiKey: false,
              isUnique: false,
              isSparse: false,
              isPartial: false,
              indexVersion: 2,
              direction: 'forward',
              indexBounds: {
                folio: [ '[-5061690658208193346, -5061690658208193346]' ]
              }
            }
          },
          rejectedPlans: []
        }
      ]
    }
  }
}
```

Podemos observar por `stage: 'SINGLE_SHARD'` que MongoDB fue a un solo shard para encontrar la  venta.

### Búsqueda por sucursal

Si por ejemplo, buscamos por sucursal Jalisco:

```javascript
db.ventas.find({ sucursal: "Jalisco" }).explain("executionStats")
```

Obtenemos lo siguiente:

```javascript
{
  queryPlanner: {
    mongosPlannerVersion: 1,
    winningPlan: {
      stage: 'SHARD_MERGE',
      shards: [
        {
          shardName: 'rs-shard2',
          connectionString: 'rs-shard2/shard2:27017',
          serverInfo: {
            host: '73cf45a1b642',
            port: 27017,
            version: '7.0.48',
            gitVersion: '6937736f0539a5d4c8edb2970255b9369cb385a5'
          },
          namespace: 'farmabajio.ventas',
          indexFilterSet: false,
          parsedQuery: { sucursal: { '$eq': 'Jalisco' } },
          queryHash: '41D1C6B6',
          planCacheKey: '41D1C6B6',
          optimizationTimeMillis: 0,
          maxIndexedOrSolutionsReached: false,
          maxIndexedAndSolutionsReached: false,
          maxScansToExplodeReached: false,
          winningPlan: {
            stage: 'SHARDING_FILTER',
            inputStage: {
              stage: 'COLLSCAN',
              filter: { sucursal: { '$eq': 'Jalisco' } },
              direction: 'forward'
            }
          },
          rejectedPlans: []
        },
        {
          shardName: 'rs-shard1',
          connectionString: 'rs-shard1/shard1:27017',
          serverInfo: {
            host: '23d6f9aa8f74',
            port: 27017,
            version: '7.0.48',
            gitVersion: '6937736f0539a5d4c8edb2970255b9369cb385a5'
          },
          namespace: 'farmabajio.ventas',
          indexFilterSet: false,
          parsedQuery: { sucursal: { '$eq': 'Jalisco' } },
          queryHash: '41D1C6B6',
          planCacheKey: '41D1C6B6',
          optimizationTimeMillis: 0,
          maxIndexedOrSolutionsReached: false,
          maxIndexedAndSolutionsReached: false,
          maxScansToExplodeReached: false,
          winningPlan: {
            stage: 'SHARDING_FILTER',
            inputStage: {
              stage: 'COLLSCAN',
              filter: { sucursal: { '$eq': 'Jalisco' } },
              direction: 'forward'
            }
          },
          rejectedPlans: []
        }
      ]
    }
  }
}
```

Observamos por `stage: 'SHARD_MERGE'` que MongoDB preguntó a todos los shards y luego unió las respuestas. Tiene sentido, porque `sucursal` como tal no forma parte de la shard key.
