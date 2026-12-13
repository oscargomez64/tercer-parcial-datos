"""
Genera recetas de prueba para la colección 'recetas', respetando el
$jsonSchema definido en comandos.md:

  - paciente: { nombre: string, edad: int (1-99), altura: double, peso: double }
  - medicamentos: arreglo (mín. 1) de { _id: objectId, nombre, cantidad, dosis: string }

Campos opcionales que también se generan: medico, fecha, sucursal.

Uso:
    python generar_recetas.py                 # 10,000 recetas en mongodb://localhost:27017, BD "farmabajio"
    python generar_recetas.py -n 25000 --db farmabajio --uri mongodb://localhost:27017
    python generar_recetas.py --limpiar       # borra las recetas existentes antes de insertar
"""

import argparse
import random
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from pymongo import MongoClient
from pymongo.errors import BulkWriteError

# ---------------------------------------------------------------------------
# Catálogos de datos
# ---------------------------------------------------------------------------

NOMBRES = [
    "Juan", "María", "José", "Guadalupe", "Luis", "Ana", "Carlos", "Fernanda",
    "Jorge", "Sofía", "Miguel", "Valeria", "Javier", "Daniela", "Roberto",
    "Lucía", "Fernando", "Camila", "Ricardo", "Paola", "Alejandro", "Andrea",
    "Eduardo", "Mariana", "Diego", "Ximena", "Raúl", "Regina", "Héctor", "Renata",
    "Óscar", "Itzel", "Arturo", "Natalia", "Sergio", "Karla", "Emilio", "Jimena",
]

APELLIDOS = [
    "Pérez", "García", "Hernández", "López", "Martínez", "González", "Rodríguez",
    "Sánchez", "Ramírez", "Flores", "Torres", "Rivera", "Gómez", "Díaz", "Cruz",
    "Morales", "Reyes", "Jiménez", "Ruiz", "Delgado", "Salas", "Ríos", "Castillo",
    "Vázquez", "Ortiz", "Mendoza", "Aguilar", "Romero", "Muñoz", "Chávez",
]

SUCURSALES = ["Aguascalientes", "Zacatecas", "Jalisco"]

# Cada medicamento tiene un _id fijo (como si viniera de un catálogo) y sus
# presentaciones/dosis habituales.
MEDICAMENTOS = [
    ("Paracetamol", ["500mg", "750mg", "1g"], ["1 cada 8 horas", "1 cada 6 horas"]),
    ("Ibuprofeno", ["200mg", "400mg", "600mg"], ["1 cada 8 horas", "1 cada 12 horas"]),
    ("Butilhioscina", ["10mg", "20mg"], ["1 cada 8 horas", "1 cada 6 horas"]),
    ("Amoxicilina", ["250mg", "500mg", "875mg"], ["1 cada 8 horas", "1 cada 12 horas"]),
    ("Naproxeno", ["250mg", "500mg"], ["1 cada 12 horas"]),
    ("Omeprazol", ["20mg", "40mg"], ["1 cada 24 horas en ayunas"]),
    ("Loratadina", ["10mg"], ["1 cada 24 horas"]),
    ("Metformina", ["500mg", "850mg"], ["1 cada 12 horas con alimentos"]),
    ("Losartán", ["50mg", "100mg"], ["1 cada 24 horas"]),
    ("Ciprofloxacino", ["250mg", "500mg"], ["1 cada 12 horas"]),
    ("Diclofenaco", ["50mg", "100mg"], ["1 cada 12 horas", "1 cada 8 horas"]),
    ("Cetirizina", ["10mg"], ["1 cada 24 horas por la noche"]),
    ("Ambroxol", ["30mg"], ["1 cada 8 horas"]),
    ("Metronidazol", ["250mg", "500mg"], ["1 cada 8 horas"]),
    ("Atorvastatina", ["10mg", "20mg", "40mg"], ["1 cada 24 horas por la noche"]),
    ("Enalapril", ["5mg", "10mg", "20mg"], ["1 cada 12 horas", "1 cada 24 horas"]),
    ("Ketorolaco", ["10mg"], ["1 cada 8 horas", "1 cada 6 horas"]),
    ("Clonazepam", ["0.5mg", "2mg"], ["1 cada 24 horas por la noche"]),
    ("Salbutamol", ["100mcg"], ["2 inhalaciones cada 6 horas"]),
    ("Azitromicina", ["500mg"], ["1 cada 24 horas por 3 días"]),
]
CATALOGO = [(ObjectId(), nombre, cantidades, dosis) for nombre, cantidades, dosis in MEDICAMENTOS]

MEDICOS = [
    {
        "nombre": f"{random.choice(NOMBRES)} {random.choice(APELLIDOS)}",
        "cedula": str(random.randint(10_000_000, 99_999_999)),
    }
    for _ in range(60)
]


# ---------------------------------------------------------------------------
# Generadores
# ---------------------------------------------------------------------------

def nombre_completo() -> str:
    return f"{random.choice(NOMBRES)} {random.choice(APELLIDOS)} {random.choice(APELLIDOS)}"


def generar_paciente() -> dict:
    edad = random.randint(1, 99)  # int de Python -> int32 en BSON
    if edad < 12:
        altura = random.uniform(0.70, 1.55)
        peso = random.uniform(8.0, 45.0)
    elif edad < 18:
        altura = random.uniform(1.40, 1.85)
        peso = random.uniform(40.0, 85.0)
    else:
        altura = random.uniform(1.48, 1.95)
        peso = random.uniform(48.0, 120.0)
    return {
        "nombre": nombre_completo(),
        "edad": edad,
        # float de Python -> double en BSON
        "altura": float(round(altura, 2)),
        "peso": float(round(peso, 1)),
    }


def generar_medicamentos() -> list:
    seleccion = random.sample(CATALOGO, k=random.randint(1, 4))
    return [
        {
            "_id": med_id,
            "nombre": nombre,
            "cantidad": random.choice(cantidades),
            "dosis": random.choice(dosis),
        }
        for med_id, nombre, cantidades, dosis in seleccion
    ]


def generar_fecha(inicio: datetime, fin: datetime) -> datetime:
    segundos = int((fin - inicio).total_seconds())
    return inicio + timedelta(seconds=random.randint(0, segundos))


def generar_receta(inicio: datetime, fin: datetime) -> dict:
    return {
        "paciente": generar_paciente(),
        "medico": random.choice(MEDICOS),
        "fecha": generar_fecha(inicio, fin),
        "sucursal": random.choice(SUCURSALES),
        "medicamentos": generar_medicamentos(),
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Genera recetas de prueba en MongoDB.")
    parser.add_argument("-n", "--cantidad", type=int, default=10_000, help="número de recetas (default: 10000)")
    parser.add_argument("--uri", default="mongodb://localhost:27017", help="URI de conexión")
    parser.add_argument("--db", default="farmabajio", help="base de datos (default: farmabajio)")
    parser.add_argument("--lote", type=int, default=1_000, help="tamaño de lote para insert_many")
    parser.add_argument("--limpiar", action="store_true", help="borra las recetas existentes antes de insertar")
    parser.add_argument("--semilla", type=int, help="semilla para resultados reproducibles")
    args = parser.parse_args()

    if args.semilla is not None:
        random.seed(args.semilla)

    cliente = MongoClient(args.uri)
    db = cliente[args.db]

    if "recetas" not in db.list_collection_names():
        raise SystemExit(
            "La colección 'recetas' no existe. Créala primero con el validador de comandos.md."
        )

    if args.limpiar:
        borradas = db.recetas.delete_many({}).deleted_count
        print(f"Recetas borradas: {borradas}")

    fin = datetime.now(timezone.utc)
    inicio = fin - timedelta(days=365 * 2)

    insertadas = 0
    while insertadas < args.cantidad:
        tam = min(args.lote, args.cantidad - insertadas)
        lote = [generar_receta(inicio, fin) for _ in range(tam)]
        try:
            res = db.recetas.insert_many(lote, ordered=False)
            insertadas += len(res.inserted_ids)
        except BulkWriteError as e:
            # Si algún documento no pasa la validación, se reporta y se detiene
            print("Error de validación:", e.details["writeErrors"][0])
            raise SystemExit(1)
        print(f"  {insertadas:>6}/{args.cantidad} recetas insertadas", end="\r")

    print(f"\nListo: {insertadas} recetas insertadas en {args.db}.recetas "
          f"(total en la colección: {db.recetas.count_documents({})})")


if __name__ == "__main__":
    main()
