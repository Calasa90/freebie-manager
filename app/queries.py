
from database import get_connection


def get_materials_by_category():
    """Devuelve el número de materiales por categoría."""

    with get_connection() as conn:
        cursor = conn.execute("""
            SELECT categoria, COUNT(*) AS total_materiales
            FROM materials
            GROUP BY categoria
            ORDER BY total_materiales DESC
        """)

        return cursor.fetchall()



def get_materials_with_stock():
    """Consulta los materiales y calcula su stock disponible."""

    with get_connection() as conn:
        cursor = conn.execute("""
            SELECT
                m.id,
                m.referencia,
                m.nombre,
                m.categoria,
                m.unidad,
                m.stock_inicial,
                COALESCE(SUM(sm.cantidad), 0) AS movimientos,
                m.stock_inicial + COALESCE(SUM(sm.cantidad), 0)
                    AS stock_disponible,
                m.ubicacion,
                m.imagen_url
            FROM materials AS m
            LEFT JOIN stock_movements AS sm
                ON m.id = sm.material_id
            GROUP BY m.id
            ORDER BY m.categoria, m.nombre
        """)

        return cursor.fetchall()


def get_all_materials():
    """Consulta todos los materiales del inventario."""

    with get_connection() as conn:
        cursor = conn.execute("""
            SELECT
                referencia,
                nombre,
                categoria,
                unidad,
                stock_inicial,
                ubicacion,
                imagen_url
            FROM materials
            ORDER BY categoria, nombre
        """)

        return cursor.fetchall()

def get_available_materials():
    """Devuelve los materiales con stock disponible para fabricar."""

    with get_connection() as conn:
        cursor = conn.execute("""
            SELECT
                m.id,
                m.referencia,
                m.nombre,
                m.unidad,
                m.stock_inicial + COALESCE(SUM(sm.cantidad), 0)
                    AS stock_disponible,
                m.imagen_url
            FROM materials AS m
            LEFT JOIN stock_movements AS sm
                ON m.id = sm.material_id
            GROUP BY m.id
            HAVING stock_disponible > 0
            ORDER BY m.nombre
        """)

        return cursor.fetchall()

if __name__ == "__main__":
    resultados = get_materials_by_category()

    print("Materiales por categoría:")
    for categoria, total in resultados:
        print(f"{categoria}: {total}")

    materiales = get_all_materials()
    print("\nTotal de materiales consultados:", len(materiales))
    print("Primer material:", materiales[0])

    # Comprobar el stock disponible
    stock = get_materials_with_stock()

    print("\nStock disponible:")
    for material in stock[:5]:
        print(
            material[0],
            "| Inicial:", material[4],
            "| Disponible:", material[6]
        )