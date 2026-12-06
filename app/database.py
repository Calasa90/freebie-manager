
import sqlite3
from pathlib import Path

# Ruta principal del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent

# Ruta de la base de datos
DB_PATH = BASE_DIR / "data" / "freebie_manager.db"



def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn



def create_tables():
    """Crea las tablas necesarias si todavía no existen."""

    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS materials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                referencia TEXT NOT NULL UNIQUE,
                nombre TEXT NOT NULL,
                categoria TEXT,
                colores TEXT,
                medidas_tamano TEXT,
                unidad TEXT NOT NULL,
                stock_inicial REAL NOT NULL DEFAULT 0,
                ubicacion TEXT,
                estado TEXT,
                precio_compra REAL,
                coste_unitario REAL,
                imagen_url TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS productions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                cantidad INTEGER NOT NULL CHECK (cantidad > 0),
                fecha TEXT NOT NULL,
                observaciones TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS stock_movements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                material_id INTEGER NOT NULL,
                production_id INTEGER,
                cantidad REAL NOT NULL CHECK (cantidad != 0),
                tipo TEXT NOT NULL,
                fecha TEXT NOT NULL,
                FOREIGN KEY (material_id) REFERENCES materials(id),
                FOREIGN KEY (production_id) REFERENCES productions(id)
            )
        """)




def show_tables():
    """Muestra las tablas existentes en la base de datos."""

    with get_connection() as conn:
        cursor = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
        """)

        for table in cursor.fetchall():
            print(table[0])


if __name__ == "__main__":
    with get_connection() as conn:
        print("Conexión con SQLite establecida correctamente.")
        print("Base de datos:", DB_PATH)
    create_tables()
    print("Tabla materials preparada correctamente.")
print("Tablas disponibles:")
show_tables()