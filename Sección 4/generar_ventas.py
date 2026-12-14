"""
Genera ventas de prueba en farmabajio.ventas y las reparte entre los shards
del clúster usando `folio` como shard key.

Estructura de cada documento (ver ejemplo.json):
    { folio: ObjectId, sucursal: string, fecha: Date, cliente: string, total: double }

Como `folio` es un ObjectId (crece con el tiempo), se usa una shard key
*hashed*: { folio: "hashed" }. Con una shard key por rango, todas las
inserciones nuevas caerían en el último chunk y, por lo tanto, en un solo shard.

Uso (conectándose al router mongos):
    python generar_ventas.py                  # 50,000 ventas
    python generar_ventas.py -n 100000 --uri mongodb://localhost:27017
    python generar_ventas.py --limpiar        # borra las ventas existentes antes de insertar
"""

import argparse
import random
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from pymongo import MongoClient

DB = "farmabajio"
COLECCION = "ventas"
SHARD_KEY = {"folio": "hashed"}

SUCURSALES = ["Aguascalientes", "Zacatecas", "Jalisco"]

NOMBRES = [
    "Juan", "María", "José", "Guadalupe", "Luis", "Ana", "Carlos", "Fernanda",
    "Jorge", "Sofía", "Miguel", "Valeria", "Javier", "Daniela", "Roberto",
    "Lucía", "Fernando", "Camila", "Ricardo", "Paola", "Alejandro", "Andrea",
    "Eduardo", "Mariana", "Diego", "Ximena", "Raúl", "Regina", "Héctor", "Renata",
]

APELLIDOS = [
    "Pérez", "García", "Hernández", "López", "Martínez", "González", "Rodríguez",
    "Sánchez", "Ramírez", "Flores", "Torres", "Rivera", "Gómez", "Díaz", "Cruz",
    "Morales", "Reyes", "Jiménez", "Ruiz", "Delgado", "Salas", "Ríos", "Castillo",
]


def generar_venta(inicio: datetime, segundos: int) -> dict:
    return {
        "folio": ObjectId(),
        "sucursal": random.choice(SUCURSALES),
        "fecha": inicio + timedelta(seconds=random.randint(0, segundos)),
        "cliente": f"{random.choice(NOMBRES)} {random.choice(APELLIDOS)}",
        # float de Python -> double en BSON
        "total": float(round(random.uniform(25.0, 3500.0), 2)),
    }


def configurar_sharding(cliente: MongoClient) -> None:
    """Habilita el sharding y fragmenta la colección si aún no lo está."""
    admin = cliente.admin
    config = cliente.config

    if config.collections.find_one({"_id": f"{DB}.{COLECCION}"}):
        print(f"{DB}.{COLECCION} ya está fragmentada.")
        return

    admin.command("enableSharding", DB)
    # Si la colección ya tiene documentos, MongoDB exige que el índice de la
    # shard key exista antes de fragmentarla.
    cliente[DB][COLECCION].create_index(list(SHARD_KEY.items()))
    admin.command("shardCollection", f"{DB}.{COLECCION}", key=SHARD_KEY)
    print(f"{DB}.{COLECCION} fragmentada con shard key {SHARD_KEY}.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera ventas de prueba en el clúster fragmentado.")
    parser.add_argument("-n", "--cantidad", type=int, default=50_000, help="número de ventas (default: 50000)")
    parser.add_argument("--uri", default="mongodb://localhost:27017", help="URI del router mongos")
    parser.add_argument("--lote", type=int, default=5_000, help="tamaño de lote para insert_many")
    parser.add_argument("--limpiar", action="store_true", help="borra las ventas existentes antes de insertar")
    parser.add_argument("--semilla", type=int, help="semilla para resultados reproducibles")
    args = parser.parse_args()

    if args.semilla is not None:
        random.seed(args.semilla)

    cliente = MongoClient(args.uri)
    if cliente.admin.command("hello").get("msg") != "isdbgrid":
        raise SystemExit("La URI no apunta a un router mongos. Conéctate al puerto del contenedor mongo-router.")

    configurar_sharding(cliente)
    ventas = cliente[DB][COLECCION]

    if args.limpiar:
        print(f"Ventas borradas: {ventas.delete_many({}).deleted_count}")

    fin = datetime.now(timezone.utc)
    inicio = fin - timedelta(days=365)
    segundos = int((fin - inicio).total_seconds())

    insertadas = 0
    while insertadas < args.cantidad:
        tam = min(args.lote, args.cantidad - insertadas)
        res = ventas.insert_many([generar_venta(inicio, segundos) for _ in range(tam)], ordered=False)
        insertadas += len(res.inserted_ids)
        print(f"  {insertadas:>6}/{args.cantidad} ventas insertadas", end="\r")

    print(f"\nListo: {insertadas} ventas insertadas (total en la colección: {ventas.count_documents({})})")

    # Documentos por shard
    por_shard = ventas.aggregate([
        {"$collStats": {"count": {}}},
        {"$project": {"_id": 0, "shard": 1, "documentos": "$count"}},
    ])
    for s in sorted(por_shard, key=lambda d: d["shard"]):
        print(f"  {s['shard']}: {s['documentos']} documentos")


if __name__ == "__main__":
    main()
