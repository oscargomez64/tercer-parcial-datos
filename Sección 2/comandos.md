## Creación de colección Recetas con validación

Para crear la colección 'recetas' con validación de campos (requiere paciente y medicamentos), utilizamos el siguiente comando en mongosh:
```javascript
db.createCollection("recetas", {
	validator: {
		$jsonSchema: {
			bsonType: "object",
			title: "Validación de Receta",
			required: [ "paciente", "medicamentos" ],
			properties: {
				paciente: {
					bsonType: "object",
					required: [ "nombre", "edad", "altura", "peso" ],
					properties: {
						nombre: {
							bsonType: "string",
							description: "El paciente debe tener nombre"
						},
						edad: {
							bsonType: "int",
							minimum: 1,
							maximum: 99,
							description: "El paciente debe tener edad (1-99)"
						},
						altura: {
							bsonType: "double",
							description: "El paciente debe registrar su altura"
						},
						peso: {
							bsonType: "double",
							description: "El paciente debe registrar su peso"
						}
					},
					description: "La receta debe llevar un paciente"
				},
				medicamentos: {
					bsonType: "array",
					minItems: 1,
					items: {
						bsonType: "object",
						required: [ "_id", "nombre", "cantidad", "dosis" ],
						properties: {
							_id: {
								bsonType: "objectId",
								description: "El medicamento debe llevar su id"
							},
							nombre: {
								bsonType: "string",
								description: "El medicamento debe llevar su nombre"
							},
							cantidad: {
								bsonType: "string",
								description: "El medicamento debe su cantidad en miligramos"
							},
							dosis: {
								bsonType: "string",
								description: "El medicamento debe indicar su dosis"
							}
						}
					},
					description: "La receta debe llevar uno o varios medicamentos"
				}
			}
		}
	}
} )
```

Ahora cada documento nuevo se verificará que cumpla con los campos obligatorios

### Ejemplo de documento válido
```javascript
db.recetas.insertOne( {
	paciente: {
		nombre: "Juan Pérez",
		edad: Int32( 21 ),
		altura: Double( 1.75 ),
		peso: Double( 80.2 )
	},
	medico: {
		nombre: "Armando Ríos",
		cedula: "12345678"
	},
	fecha: Date(),
	sucursal: "Aguascalientes",
	medicamentos: [
		{
			_id: ObjectId(),
			nombre: "Paracetamol",
			cantidad: "500mg",
			dosis: "1 cada 8 horas"
		},
		{
			_id: ObjectId(),
			nombre: "Butilhioscina",
			cantidad: "10mg",
			dosis: "1 cada 8 horas"
		}
	]
} )
```
Resultado esperado (el ObjectId puede variar):
```javascript
{
  acknowledged: true,
  insertedId: ObjectId('6b1e2a6aaebebb2485bd497b')
}
```

### Ejemplo de documento no válido
```javascript
db.recetas.insertOne( {
	paciente: {
		nombre: "Javier Delgado",
		edad: Int32( 27 ),
		altura: Double( 1.68 ),
		peso: Double( 65.3 )
	},
	medico: {
		nombre: "Roberto Salas",
		cedula: "91011123"
	},
	fecha: Date(),
	sucursal: "Aguascalientes"
} )
```

Resultado esperado:
```javascript
Uncaught:
MongoServerError: Document failed validation
Additional information: {
  failingDocumentId: ObjectId('6b1e2aceaebebb2485bd497c'),
  details: {
    operatorName: '$jsonSchema',
    title: 'Validación de Receta',
    schemaRulesNotSatisfied: [
      {
        operatorName: 'required',
        specifiedAs: { required: [ 'paciente', 'medicamentos' ] },
        missingProperties: [ 'medicamentos' ]
      }
    ]
  }
}
```

## Creación de índice

Se utilizará el campo anidado `paciente.nombre` junto con la fecha para la creación del índice.

```javascript
db.recetas.createIndex(
	{ "paciente.nombre": 1, fecha: -1 },
	{ name: "idx_paciente_fecha" }
)
```

- `paciente.nombre: 1` hace que la búsqueda por paciente use el índice en vez de recorrer toda la colección.
- `fecha: -1` deja las recetas de cada paciente ya ordenadas de la más reciente a la más antigua.

### Comportamiento antes del índice
```javascript
db.recetas.find({ "paciente.nombre": "Juan Salas Torres" }).explain("executionStats")
```
Si buscamos una receta por nombre de paciente (ej. Juan Salas Torres), los stats de ejecución de de comando muestran lo siguiente:

```javascript
{
  explainVersion: '1',
  queryPlanner: {
    namespace: 'farmabajio.recetas',
    indexFilterSet: false,
    parsedQuery: { 'paciente.nombre': { '$eq': 'Juan Salas Torres' } },
    queryHash: 'EA31933B',
    planCacheKey: 'EA31933B',
    optimizationTimeMillis: 0,
    maxIndexedOrSolutionsReached: false,
    maxIndexedAndSolutionsReached: false,
    maxScansToExplodeReached: false,
    winningPlan: {
      stage: 'COLLSCAN',
      filter: { 'paciente.nombre': { '$eq': 'Juan Salas Torres' } },
      direction: 'forward'
    },
    rejectedPlans: []
  },
  executionStats: {
    executionSuccess: true,
    nReturned: 1,
    executionTimeMillis: 11,
    totalKeysExamined: 0,
    totalDocsExamined: 10001,
    executionStages: {
      stage: 'COLLSCAN',
      filter: { 'paciente.nombre': { '$eq': 'Juan Salas Torres' } },
      nReturned: 1,
      executionTimeMillisEstimate: 2,
      works: 10002,
      advanced: 1,
      needTime: 10000,
      needYield: 0,
      saveState: 10,
      restoreState: 10,
      isEOF: 1,
      direction: 'forward',
      docsExamined: 10001
    }
  },
  command: {
    find: 'recetas',
    filter: { 'paciente.nombre': 'Juan Salas Torres' },
    '$db': 'farmabajio'
  },
  serverInfo: {
    host: '5bd8471b2716',
    port: 27017,
    version: '7.0.48',
    gitVersion: '6937736f0539a5d4c8edb2970255b9369cb385a5'
  },
  serverParameters: {
    internalQueryFacetBufferSizeBytes: 104857600,
    internalQueryFacetMaxOutputDocSizeBytes: 104857600,
    internalLookupStageIntermediateDocumentMaxSizeBytes: 104857600,
    internalDocumentSourceGroupMaxMemoryBytes: 104857600,
    internalQueryMaxBlockingSortMemoryUsageBytes: 104857600,
    internalQueryProhibitBlockingMergeOnMongoS: 0,
    internalQueryMaxAddToSetBytes: 104857600,
    internalDocumentSourceSetWindowFieldsMaxMemoryBytes: 104857600,
    internalQueryFrameworkControl: 'forceClassicEngine'
  },
  ok: 1
}
```

### Comportamiento después del índice

```javascript
{
  explainVersion: '1',
  queryPlanner: {
    namespace: 'farmabajio.recetas',
    indexFilterSet: false,
    parsedQuery: { 'paciente.nombre': { '$eq': 'Juan Salas Torres' } },
    queryHash: 'EA31933B',
    planCacheKey: '1364A053',
    optimizationTimeMillis: 2,
    maxIndexedOrSolutionsReached: false,
    maxIndexedAndSolutionsReached: false,
    maxScansToExplodeReached: false,
    winningPlan: {
      stage: 'FETCH',
      inputStage: {
        stage: 'IXSCAN',
        keyPattern: { 'paciente.nombre': 1, fecha: -1 },
        indexName: 'idx_paciente_fecha',
        isMultiKey: false,
        multiKeyPaths: { 'paciente.nombre': [], fecha: [] },
        isUnique: false,
        isSparse: false,
        isPartial: false,
        indexVersion: 2,
        direction: 'forward',
        indexBounds: {
          'paciente.nombre': [ '["Juan Salas Torres", "Juan Salas Torres"]' ],
          fecha: [ '[MaxKey, MinKey]' ]
        }
      }
    },
    rejectedPlans: []
  },
  executionStats: {
    executionSuccess: true,
    nReturned: 1,
    executionTimeMillis: 4,
    totalKeysExamined: 1,
    totalDocsExamined: 1,
    executionStages: {
      stage: 'FETCH',
      nReturned: 1,
      executionTimeMillisEstimate: 0,
      works: 2,
      advanced: 1,
      needTime: 0,
      needYield: 0,
      saveState: 0,
      restoreState: 0,
      isEOF: 1,
      docsExamined: 1,
      alreadyHasObj: 0,
      inputStage: {
        stage: 'IXSCAN',
        nReturned: 1,
        executionTimeMillisEstimate: 0,
        works: 2,
        advanced: 1,
        needTime: 0,
        needYield: 0,
        saveState: 0,
        restoreState: 0,
        isEOF: 1,
        keyPattern: { 'paciente.nombre': 1, fecha: -1 },
        indexName: 'idx_paciente_fecha',
        isMultiKey: false,
        multiKeyPaths: { 'paciente.nombre': [], fecha: [] },
        isUnique: false,
        isSparse: false,
        isPartial: false,
        indexVersion: 2,
        direction: 'forward',
        indexBounds: {
          'paciente.nombre': [ '["Juan Salas Torres", "Juan Salas Torres"]' ],
          fecha: [ '[MaxKey, MinKey]' ]
        },
        keysExamined: 1,
        seeks: 1,
        dupsTested: 0,
        dupsDropped: 0
      }
    }
  },
  command: {
    find: 'recetas',
    filter: { 'paciente.nombre': 'Juan Salas Torres' },
    '$db': 'farmabajio'
  },
  serverInfo: {
    host: '5bd8471b2716',
    port: 27017,
    version: '7.0.48',
    gitVersion: '6937736f0539a5d4c8edb2970255b9369cb385a5'
  },
  serverParameters: {
    internalQueryFacetBufferSizeBytes: 104857600,
    internalQueryFacetMaxOutputDocSizeBytes: 104857600,
    internalLookupStageIntermediateDocumentMaxSizeBytes: 104857600,
    internalDocumentSourceGroupMaxMemoryBytes: 104857600,
    internalQueryMaxBlockingSortMemoryUsageBytes: 104857600,
    internalQueryProhibitBlockingMergeOnMongoS: 0,
    internalQueryMaxAddToSetBytes: 104857600,
    internalDocumentSourceSetWindowFieldsMaxMemoryBytes: 104857600,
    internalQueryFrameworkControl: 'forceClassicEngine'
  },
  ok: 1
}
```

### Análisis de los cambios

#### 1. Plan de ejecución: `COLLSCAN` → `FETCH` + `IXSCAN`

| | Antes | Después |
|---|---|---|
| `winningPlan.stage` | `COLLSCAN` | `FETCH` ← `IXSCAN` (`idx_paciente_fecha`) |

- **Antes:** al no existir un índice sobre `paciente.nombre`, la única opción era `COLLSCAN`, que recorre la colección completa y aplica el filtro a cada documento.
- **Después:** la consulta se resuelve en dos etapas. `IXSCAN` busca el nombre en el índice y obtiene la ubicación de los documentos que coinciden; `FETCH` lee únicamente esos documentos. La etapa `FETCH` ya no lleva `filter`, porque el índice resolvió la condición por completo.

#### 2. Trabajo realizado

| Métrica | Antes | Después |
|---|---|---|
| `totalDocsExamined` | 10,001 | 1 |
| `totalKeysExamined` | 0 | 1 |
| `works` | 10,002 | 2 |
| `needTime` | 10,000 | 0 |

- **`totalDocsExamined`:** sin índice se leyeron todos los documentos de la colección para encontrar una sola receta; con el índice se leyó exactamente una.
- **`totalKeysExamined`:** pasa de 0 (no había índice) a 1 (se consultó una sola entrada del índice).
- La proporción entre documentos examinados y devueltos (`nReturned: 1`) pasa de 10,001:1 a 1:1, que es el caso ideal.
- **`works` / `needTime`:** antes el motor dedicó 10,000 pasos a revisar documentos que no coincidían; después no hubo ninguno.
