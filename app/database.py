"""Conexión y esquema SQLite de Freebie Manager.

La migración es incremental: conserva los registros existentes y añade
las columnas/tablas que falten. No elimina ni recrea tablas con datos.
"""

import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "freebie_manager.db"


def get_connection():
    """Abre una conexión SQLite con claves foráneas activadas."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _add_column_if_missing(conn, table, column, definition):
    """Añade una columna a una tabla existente sin borrar sus filas."""
    existing = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
    if column not in existing:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def create_tables():
    """Crea el esquema y aplica las ampliaciones compatibles existentes."""
    with get_connection() as conn:
        # Materiales disponibles en el taller.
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

        # Cada fila es una fabricación real (un lote de N freebies).
        conn.execute("""
            CREATE TABLE IF NOT EXISTS productions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                cantidad INTEGER NOT NULL CHECK (cantidad > 0),
                fecha TEXT NOT NULL,
                observaciones TEXT,
                codigo TEXT,
                design_id INTEGER REFERENCES designs(id)
            )
        """)

        # Compatibilidad con la tabla productions creada en versiones previas.
        _add_column_if_missing(conn, "productions", "codigo", "TEXT")
        _add_column_if_missing(
            conn, "productions", "design_id", "INTEGER REFERENCES designs(id)"
        )

        # Movimientos de materiales: negativos para consumo, positivos para entradas.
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

        # Catálogo de modelos reutilizables. Guardar un diseño no crea stock.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS designs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo TEXT NOT NULL UNIQUE,
                nombre TEXT NOT NULL,
                categoria TEXT,
                descripcion TEXT,
                imagen_url TEXT,
                fecha_creacion TEXT NOT NULL DEFAULT (date('now'))
            )
        """)

        # Receta: cantidades de material necesarias PARA UNA unidad.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS design_materials (
                design_id INTEGER NOT NULL,
                material_id INTEGER NOT NULL,
                cantidad REAL NOT NULL CHECK (cantidad > 0),
                PRIMARY KEY (design_id, material_id),
                FOREIGN KEY (design_id) REFERENCES designs(id),
                FOREIGN KEY (material_id) REFERENCES materials(id)
            )
        """)

        # Salidas de freebies terminados: regalos, entregas, etc.
        # Si una fabricación no tiene diseño, la salida puede vincularse al lote.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS freebie_deliveries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                design_id INTEGER REFERENCES designs(id),
                production_id INTEGER REFERENCES productions(id),
                cantidad INTEGER NOT NULL CHECK (cantidad > 0),
                fecha TEXT NOT NULL,
                destinatario TEXT,
                observaciones TEXT,
                CHECK (design_id IS NOT NULL OR production_id IS NOT NULL)
            )
        """)

        # Una fabricación se puede consultar con sus materiales realmente usados,
        # incluso si posteriormente cambia la receta del diseño.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS production_materials (
                production_id INTEGER NOT NULL,
                material_id INTEGER NOT NULL,
                cantidad_por_unidad REAL NOT NULL CHECK (cantidad_por_unidad > 0),
                cantidad_total REAL NOT NULL CHECK (cantidad_total > 0),
                PRIMARY KEY (production_id, material_id),
                FOREIGN KEY (production_id) REFERENCES productions(id),
                FOREIGN KEY (material_id) REFERENCES materials(id)
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_stock_movements_material
            ON stock_movements(material_id)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_productions_design
            ON productions(design_id)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_deliveries_design
            ON freebie_deliveries(design_id)
        """)


def show_tables():
    """Lista las tablas de la base de datos."""
    with get_connection() as conn:
        for (name,) in conn.execute("""
            SELECT name FROM sqlite_master
            WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """):
            print(name)


if __name__ == "__main__":
    create_tables()
    print("Base de datos:", DB_PATH)
    print("Tablas disponibles:")
    show_tables()
