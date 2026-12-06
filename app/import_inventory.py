from pathlib import Path
import pandas as pd
from database import get_connection, create_tables

# Ruta principal del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent

# Archivo preparado durante la fase de limpieza
CSV_PATH = BASE_DIR / "data" / "freebie_inventory_clean.csv"

# Cargar inventario
df = pd.read_csv(CSV_PATH)

print("Materiales encontrados:", len(df))
print("Columnas disponibles:")
print(df.columns.tolist())


# Asegurar que existe la tabla materials
create_tables()

# Importar los materiales a SQLite
with get_connection() as conn:
    for _, material in df.iterrows():
        conn.execute("""
            INSERT OR IGNORE INTO materials (
                referencia,
                nombre,
                categoria,
                colores,
                medidas_tamano,
                unidad,
                stock_inicial,
                ubicacion,
                estado,
                precio_compra,
                coste_unitario,
                imagen_url
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, tuple(
            None if pd.isna(value) else value
            for value in material
        ))

print("Importación finalizada.")

