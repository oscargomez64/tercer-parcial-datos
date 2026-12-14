## Creación de replica set en Docker Compose

Creamos el archivo `docker-compose.yml` en la carpeta raíz del repositorio, con la configuración para tres nodos:

```yaml
services:
  mongo1:
    image: mongo:7.0.48-jammy
    container_name: mongo1
    command: ["--replSet", "rs0", "--bind_ip_all", "--port", "27017"]
    ports:
      - 27017:27017
    healthcheck:
      test: echo "try { rs.status() } catch (err) { rs.initiate({_id:'rs0',members:[{_id:0,host:'mongo1:27017',priority:2},{_id:1,host:'mongo2:27017',priority:1},{_id:2,host:'mongo3:27017',priority:1}]}) }" | mongosh --port 27017 --quiet
      interval: 5s
      timeout: 30s
      start_period: 0s
      start_interval: 1s
      retries: 30
    volumes:
      - "mongo1_data:/data/db"
    networks:
      - mongo-cluster
    restart: unless-stopped
  
  mongo2:
    image: mongo:7.0.48-jammy
    container_name: mongo2
    command: ["--replSet", "rs0", "--bind_ip_all", "--port", "27017"]
    ports:
      - 27018:27017
    volumes:
      - "mongo2_data:/data/db"
    networks:
      - mongo-cluster
    restart: unless-stopped
  
  mongo3:
    image: mongo:7.0.48-jammy
    container_name: mongo3
    command: ["--replSet", "rs0", "--bind_ip_all", "--port", "27017"]
    ports:
      - 27019:27017
    volumes:
      - "mongo3_data:/data/db"
    networks:
      - mongo-cluster
    restart: unless-stopped

volumes:
  mongo1_data:
  mongo2_data:
  mongo3_data:

networks:
  mongo-cluster:
    driver: bridge
```

Guardamos y ejecutamos el siguiente comando: `docker compose up -d`. Esperamos unos 10 a 30 segundos y ejecutamos el comando `docker exec -it mongo1 mongosh --eval "rs.status().members.map(m => ({name: m.name, stateStr: m.stateStr}))"`.

La salida nos debe mostrar algo así:

```javascript
[
  { name: 'mongo1:27017', stateStr: 'PRIMARY' },
  { name: 'mongo2:27017', stateStr: 'SECONDARY' },
  { name: 'mongo3:27017', stateStr: 'SECONDARY' }
]
```

Esto nos indica que el contenedor `mongo1` es el primario, mientras que los contenedores `mongo2` y `mongo3` son los secundarios.

## Replicación de datos en los nodos secundarios

`docker exec -it mongo1 mongosh`

Dentro del nodo primario (`mongo1`), creamos dos recetas:

```javascript
db.recetas.insertMany( [
	{
		paciente: {
			nombre: "Alberto García",
			edad: Int32( 32 ),
			altura: Double( 1.82 ),
			peso: Double( 100 )
		},
		medico: {
			nombre: "Saúl Romo",
			cedula: "65812397"
		},
		fecha: Date(),
		sucursal: "Aguascalientes",
		medicamentos: [
			{
				_id: ObjectId(),
				nombre: "Naproxeno",
				cantidad: "250mg",
				dosis: "1 cada 8 horas"
			}
		]
	},
	{
		paciente: {
			nombre: "Luisa Ramos",
			edad: Int32( 25 ),
			altura: Double( 1.68 ),
			peso: Double( 90 )
		},
		medico: {
			nombre: "María Salas",
			cedula: "64973120"
		},
		fecha: Date(),
		sucursal: "Jalisco",
		medicamentos: [
			{
				_id: ObjectId(),
				nombre: "Ibuprofeno",
				cantidad: "600mg",
				dosis: "1 cada 8 horas"
			},
			{
				_id: ObjectId(),
				nombre: "Omeprazol",
				cantidad: "20mg",
				dosis: "1 cada 24 horas"
			}
		]
	}
 ] )
```

Salida esperada:

```javascript
{
  acknowledged: true,
  insertedIds: {
    '0': ObjectId('6b1f27011d408f57e74bc2b3'),
    '1': ObjectId('6b1f27011d408f57e74bc2b4')
  }
}
```
Ahora, ingresamos a un nodo secundario (`mongo2` o `mnongo3`) y buscamos las recetas recién agregadas.

*Nodo 2: Alberto García*

`docker exec -it mongo2 mongosh`

```javascript
db.recetas.find({ "paciente.nombre": "Alberto García" })
```

Salida esperada:

```javascript
[
  {
    _id: ObjectId('6b1f27011d408f57e74bc2b3'),
    paciente: { nombre: 'Alberto García', edad: 32, altura: 1.82, peso: 100 },
    medico: { nombre: 'Saúl Romo', cedula: '65812397' },
    fecha: 'Sun Dec 13 2026 23:15:13 GMT+0000 (Coordinated Universal Time)',
    sucursal: 'Aguascalientes',
    medicamentos: [
      {
        _id: ObjectId('6b1f27011d408f57e74bc2b0'),
        nombre: 'Naproxeno',
        cantidad: '250mg',
        dosis: '1 cada 8 horas'
      }
    ]
  }
]
```

*Nodo 3: Luisa Ramos*
`docker exec -it mongo3 mongosh`

```javascript
db.recetas.find({ "paciente.nombre": "Luisa Ramos" })
```

Salida esperada:

```javascript
[
  {
    _id: ObjectId('6b1f27011d408f57e74bc2b4'),
    paciente: { nombre: 'Luisa Ramos', edad: 25, altura: 1.68, peso: 90 },
    medico: { nombre: 'María Salas', cedula: '64973120' },
    fecha: 'Sun Dec 13 2026 23:15:13 GMT+0000 (Coordinated Universal Time)',
    sucursal: 'Jalisco',
    medicamentos: [
      {
        _id: ObjectId('6b1f27011d408f57e74bc2b1'),
        nombre: 'Ibuprofeno',
        cantidad: '600mg',
        dosis: '1 cada 8 horas'
      },
      {
        _id: ObjectId('6b1f27011d408f57e74bc2b2'),
        nombre: 'Omeprazol',
        cantidad: '20mg',
        dosis: '1 cada 24 horas'
      }
    ]
  }
]
```

## Apagar nodo primario

El nodo primario se apaga con el comando `docker compose down mongo1`. Toma alrededor de 10 segundos para la elección de un nuevo nodo primario.

```javascript
[
  { name: 'mongo1:27017', stateStr: '(not reachable/healthy)' },
  { name: 'mongo2:27017', stateStr: 'PRIMARY' },
  { name: 'mongo3:27017', stateStr: 'SECONDARY' }
]
```

En este caso, `mongo2` es elegido como el primario.

Si volvemos a iniciar `mongo1`, luego de un rato este vuelve a ser el primario.

```javascript
[
  { name: 'mongo1:27017', stateStr: 'PRIMARY' },
  { name: 'mongo2:27017', stateStr: 'SECONDARY' },
  { name: 'mongo3:27017', stateStr: 'SECONDARY' }
]
```

Esto sucede porque `mongo1` tiene mayor prioridad de elección frente a `mongo2` y `mongo3` (es decir, estamos comparando una prioridad 2 contra 1).
En resumen, al momento de reelegir el nodo primario, aquel con mayor prioridad gana por default.

## ¿Qué pasa si apagamos dos nodos?

Si se apagan dos nodos, no se puede guardar información, ya que un nodo por sí solo pasa a ser secundario por default al no contar con mayoría para reelegir el primario.
Lo que si se puede hacer con un solo nodo es leer la información guardada en dicho nodo.
