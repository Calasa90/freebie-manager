"""Consultas y operaciones de producción de Freebie Manager."""
from datetime import date
from database import get_connection, create_tables


def get_materials_by_category():
    with get_connection() as conn:
        return conn.execute("SELECT categoria, COUNT(*) FROM materials GROUP BY categoria ORDER BY COUNT(*) DESC").fetchall()


def get_materials_with_stock():
    with get_connection() as conn:
        return conn.execute("""
            SELECT m.id, m.referencia, m.nombre, m.categoria, m.unidad,
                   m.stock_inicial, COALESCE(SUM(sm.cantidad), 0),
                   m.stock_inicial + COALESCE(SUM(sm.cantidad), 0),
                   m.ubicacion, m.imagen_url
            FROM materials m LEFT JOIN stock_movements sm ON sm.material_id=m.id
            GROUP BY m.id ORDER BY m.categoria, m.nombre
        """).fetchall()


def get_all_materials():
    with get_connection() as conn:
        return conn.execute("""
            SELECT referencia, nombre, categoria, unidad, stock_inicial, ubicacion, imagen_url
            FROM materials ORDER BY categoria, nombre
        """).fetchall()


def get_available_materials():
    with get_connection() as conn:
        return conn.execute("""
            SELECT m.id, m.referencia, m.nombre, m.unidad,
                   m.stock_inicial + COALESCE(SUM(sm.cantidad), 0) AS stock_disponible,
                   m.imagen_url
            FROM materials m LEFT JOIN stock_movements sm ON sm.material_id=m.id
            GROUP BY m.id HAVING stock_disponible > 0 ORDER BY m.nombre
        """).fetchall()


def save_production(name, code, units, recipe, save_as_design=False):
    """Guarda fabricación y consumos de forma atómica; nunca permite stock negativo.

    recipe: lista de dicts con material_id y cantidad POR UNA unidad.
    Si el código ya existe como diseño, se reutiliza solo si la receta coincide.
    """
    name, code = name.strip(), code.strip()
    if not name or not code:
        raise ValueError("Indica nombre y código del freebie.")
    if not isinstance(units, int) or units < 1:
        raise ValueError("Las unidades fabricadas deben ser un entero positivo.")
    if not recipe:
        raise ValueError("Añade al menos un material.")
    normalized = {}
    for item in recipe:
        material_id = int(item["material_id"])
        amount = float(item["cantidad"])
        if amount <= 0 or not (amount < float("inf")):
            raise ValueError("Las cantidades deben ser positivas y finitas.")
        if material_id in normalized:
            raise ValueError("Hay materiales repetidos en la receta.")
        normalized[material_id] = amount

    today = date.today().isoformat()
    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        # Verificar stock dentro de la misma transacción para evitar consumos dobles.
        for material_id, per_unit in normalized.items():
            row = conn.execute("""
                SELECT m.nombre, m.stock_inicial + COALESCE(SUM(sm.cantidad), 0)
                FROM materials m LEFT JOIN stock_movements sm ON sm.material_id=m.id
                WHERE m.id=? GROUP BY m.id
            """, (material_id,)).fetchone()
            if row is None:
                raise ValueError(f"El material {material_id} ya no existe.")
            required = per_unit * units
            if required > float(row[1]) + 1e-9:
                raise ValueError(f"Stock insuficiente de {row[0]}: necesitas {required:g} y tienes {row[1]:g}.")

        existing = conn.execute("SELECT id FROM designs WHERE codigo=?", (code,)).fetchone()
        design_id = existing[0] if existing else None
        if design_id is not None:
            old = dict(conn.execute(
                "SELECT material_id, cantidad FROM design_materials WHERE design_id=?", (design_id,)
            ).fetchall())
            if old.keys() != normalized.keys() or any(abs(old[k]-v)>1e-9 for k,v in normalized.items()):
                raise ValueError("Ese código ya pertenece a un diseño con otra receta. Usa su receta o un código nuevo.")
        elif save_as_design:
            cur = conn.execute("INSERT INTO designs (codigo, nombre) VALUES (?, ?)", (code, name))
            design_id = cur.lastrowid
            conn.executemany(
                "INSERT INTO design_materials (design_id, material_id, cantidad) VALUES (?, ?, ?)",
                [(design_id, mid, amount) for mid, amount in normalized.items()],
            )

        cur = conn.execute("""
            INSERT INTO productions (nombre, cantidad, fecha, codigo, design_id)
            VALUES (?, ?, ?, ?, ?)
        """, (name, units, today, code, design_id))
        production_id = cur.lastrowid
        for mid, amount in normalized.items():
            total = amount * units
            conn.execute("""
                INSERT INTO production_materials
                (production_id, material_id, cantidad_por_unidad, cantidad_total)
                VALUES (?, ?, ?, ?)
            """, (production_id, mid, amount, total))
            conn.execute("""
                INSERT INTO stock_movements (material_id, production_id, cantidad, tipo, fecha)
                VALUES (?, ?, ?, 'fabricacion', ?)
            """, (mid, production_id, -total, today))
        return production_id


def get_recent_productions(limit=10):
    with get_connection() as conn:
        return conn.execute("""
            SELECT id, fecha, codigo, nombre, cantidad,
                   CASE WHEN design_id IS NULL THEN 'No' ELSE 'Sí' END
            FROM productions ORDER BY id DESC LIMIT ?
        """, (limit,)).fetchall()


if __name__ == "__main__":
    create_tables()
    print("Materiales disponibles:", len(get_available_materials()))

# ============================================================
# DISEÑOS: catálogo, receta, costes y fabricación desde ficha
# ============================================================
def get_design_catalog():
    """Stock terminado = unidades producidas - entregadas.

    Coste estimado usa el coste_unitario actual del inventario.
    Si falta un precio, se informa en lugar de dar un coste incompleto.
    """
    with get_connection() as conn:
        return conn.execute("""
            SELECT d.id, d.codigo, d.nombre, d.imagen_url,
                   COALESCE((SELECT SUM(p.cantidad) FROM productions p
                             WHERE p.design_id = d.id), 0)
                   - COALESCE((SELECT SUM(f.cantidad) FROM freebie_deliveries f
                               WHERE f.design_id = d.id), 0) AS stock,
                   COALESCE((SELECT SUM(dm.cantidad * m.coste_unitario)
                             FROM design_materials dm JOIN materials m ON m.id = dm.material_id
                             WHERE dm.design_id = d.id), 0) AS coste,
                   (SELECT COUNT(*) FROM design_materials dm JOIN materials m ON m.id = dm.material_id
                    WHERE dm.design_id = d.id AND m.coste_unitario IS NULL) AS precios_faltantes
            FROM designs d ORDER BY d.nombre, d.codigo
        """).fetchall()


def get_design_recipe(design_id):
    """Devuelve materiales por unidad, existencias y precio para un diseño."""
    with get_connection() as conn:
        return conn.execute("""
            SELECT dm.material_id, m.nombre, dm.cantidad, m.unidad,
                   m.stock_inicial + COALESCE((SELECT SUM(sm.cantidad)
                       FROM stock_movements sm WHERE sm.material_id=m.id), 0) AS stock,
                   m.coste_unitario
            FROM design_materials dm JOIN materials m ON m.id=dm.material_id
            WHERE dm.design_id=? ORDER BY m.nombre
        """, (design_id,)).fetchall()


def update_design_image(design_id, image_path):
    with get_connection() as conn:
        result = conn.execute(
            "UPDATE designs SET imagen_url=? WHERE id=?", (image_path, design_id)
        )
        if result.rowcount != 1:
            raise ValueError("El diseño ya no existe.")


def manufacture_design(design_id, units):
    """Fabricar desde la receta guardada y descontar materiales atómicamente."""
    if not isinstance(units, int) or units < 1:
        raise ValueError("Introduce un número positivo de unidades.")
    today = date.today().isoformat()
    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        design = conn.execute(
            "SELECT codigo, nombre FROM designs WHERE id=?", (design_id,)
        ).fetchone()
        if design is None:
            raise ValueError("El diseño no existe.")
        recipe = conn.execute("""
            SELECT dm.material_id, dm.cantidad, m.nombre,
                   m.stock_inicial + COALESCE((SELECT SUM(sm.cantidad)
                   FROM stock_movements sm WHERE sm.material_id=m.id), 0)
            FROM design_materials dm JOIN materials m ON m.id=dm.material_id
            WHERE dm.design_id=?
        """, (design_id,)).fetchall()
        if not recipe:
            raise ValueError("El diseño no tiene materiales asociados.")
        for mid, per_unit, name, available in recipe:
            required = per_unit * units
            if required > available + 1e-9:
                raise ValueError(
                    f"Stock insuficiente de {name}: necesitas {required:g} y tienes {available:g}."
                )
        cur = conn.execute("""
            INSERT INTO productions (nombre, cantidad, fecha, codigo, design_id)
            VALUES (?, ?, ?, ?, ?)
        """, (design[1], units, today, design[0], design_id))
        production_id = cur.lastrowid
        for mid, per_unit, _, _ in recipe:
            total = per_unit * units
            conn.execute("""
                INSERT INTO production_materials
                    (production_id, material_id, cantidad_por_unidad, cantidad_total)
                VALUES (?, ?, ?, ?)
            """, (production_id, mid, per_unit, total))
            conn.execute("""
                INSERT INTO stock_movements (material_id, production_id, cantidad, tipo, fecha)
                VALUES (?, ?, ?, 'fabricacion', ?)
            """, (mid, production_id, -total, today))
        return production_id


# ============================================================
# ENTREGAS: descontar freebies terminados sin tocar materiales
# ============================================================
def get_deliverable_designs():
    """Diseños con unidades terminadas disponibles."""
    return [row for row in get_design_catalog() if row[4] > 0]


def register_design_delivery(design_id, quantity, delivery_date, recipient="", notes=""):
    """Registra una entrega de forma atómica y evita stock negativo."""
    from datetime import date as date_type
    if not isinstance(quantity, int) or quantity < 1:
        raise ValueError("La cantidad entregada debe ser un entero positivo.")
    try:
        date_type.fromisoformat(str(delivery_date))
    except ValueError as exc:
        raise ValueError("La fecha no es válida.") from exc
    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        design = conn.execute("SELECT nombre FROM designs WHERE id=?", (design_id,)).fetchone()
        if design is None:
            raise ValueError("El diseño seleccionado ya no existe.")
        produced = conn.execute(
            "SELECT COALESCE(SUM(cantidad), 0) FROM productions WHERE design_id=?", (design_id,)
        ).fetchone()[0]
        delivered = conn.execute(
            "SELECT COALESCE(SUM(cantidad), 0) FROM freebie_deliveries WHERE design_id=?", (design_id,)
        ).fetchone()[0]
        available = produced - delivered
        if quantity > available:
            raise ValueError(
                f"Stock insuficiente de {design[0]}: quedan {available:g} unidades."
            )
        cursor = conn.execute("""
            INSERT INTO freebie_deliveries
                (design_id, production_id, cantidad, fecha, destinatario, observaciones)
            VALUES (?, NULL, ?, ?, ?, ?)
        """, (design_id, quantity, str(delivery_date), recipient.strip(), notes.strip()))
        return cursor.lastrowid


def get_recent_deliveries(limit=30):
    """Historial de entregas de diseños, ordenado por fecha e ID."""
    with get_connection() as conn:
        return conn.execute("""
            SELECT fd.fecha, d.codigo, d.nombre, fd.cantidad,
                   COALESCE(fd.destinatario, ''), COALESCE(fd.observaciones, '')
            FROM freebie_deliveries fd
            JOIN designs d ON d.id=fd.design_id
            ORDER BY fd.fecha DESC, fd.id DESC LIMIT ?
        """, (limit,)).fetchall()


# ============================================================
# INVENTARIO: altas, reposiciones, ajustes y edición de fichas
# ============================================================
def get_material_detail(material_id):
    """Ficha completa y stock calculado a partir del historial."""
    with get_connection() as conn:
        return conn.execute("""
            SELECT m.id, m.referencia, m.nombre, m.categoria, m.colores,
                   m.medidas_tamano, m.unidad, m.ubicacion, m.estado,
                   m.precio_compra, m.coste_unitario, m.imagen_url,
                   m.stock_inicial + COALESCE((SELECT SUM(cantidad)
                   FROM stock_movements WHERE material_id=m.id),0)
            FROM materials m WHERE m.id=?
        """, (material_id,)).fetchone()


def create_material(reference, name, category, colors, size, unit, quantity,
                    purchase_price=None, location="", status="Disponible", image_url=""):
    """Crea un material nuevo. La cantidad inicial solo se establece al darlo de alta."""
    import math
    reference, name, unit = reference.strip().upper(), name.strip(), unit.strip()
    if not reference or not name or not unit:
        raise ValueError("Referencia, nombre y unidad son obligatorios.")
    quantity = float(quantity)
    if not math.isfinite(quantity) or quantity < 0:
        raise ValueError("La cantidad inicial debe ser válida y no negativa.")
    if purchase_price is not None:
        purchase_price = float(purchase_price)
        if not math.isfinite(purchase_price) or purchase_price < 0:
            raise ValueError("El precio debe ser válido y no negativo.")
    cost = purchase_price / quantity if purchase_price is not None and quantity > 0 else None
    with get_connection() as conn:
        try:
            cursor = conn.execute("""
                INSERT INTO materials
                (referencia,nombre,categoria,colores,medidas_tamano,unidad,
                 stock_inicial,ubicacion,estado,precio_compra,coste_unitario,imagen_url)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """, (reference,name,category.strip(),colors.strip(),size.strip(),unit,
                  quantity,location.strip(),status.strip(),purchase_price,cost,image_url.strip()))
        except __import__('sqlite3').IntegrityError as exc:
            raise ValueError("La referencia ya existe. Usa Reponer stock si es el mismo material.") from exc
        return cursor.lastrowid


def replenish_material(material_id, quantity, purchase_price=None):
    """Añade existencias sin modificar stock_inicial; registra el movimiento.

    El coste medio se recalcula si ambos costes son conocidos. Si el precio
    antiguo es desconocido y hay existencias previas, sigue siendo desconocido.
    """
    import math
    quantity = float(quantity)
    if not math.isfinite(quantity) or quantity <= 0:
        raise ValueError("La reposición debe ser mayor que cero.")
    if purchase_price is not None:
        purchase_price = float(purchase_price)
        if not math.isfinite(purchase_price) or purchase_price < 0:
            raise ValueError("El precio de compra no puede ser negativo.")
    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("""
            SELECT m.stock_inicial + COALESCE(SUM(sm.cantidad),0), m.coste_unitario
            FROM materials m LEFT JOIN stock_movements sm ON sm.material_id=m.id
            WHERE m.id=? GROUP BY m.id
        """, (material_id,)).fetchone()
        if row is None:
            raise ValueError("El material no existe.")
        current, old_cost = float(row[0]), row[1]
        if current < -1e-9:
            raise ValueError("El stock actual es negativo. Revisa el inventario antes de reponer.")
        conn.execute("""
            INSERT INTO stock_movements(material_id,production_id,cantidad,tipo,fecha)
            VALUES (?,NULL,?,'reposicion',?)
        """, (material_id,quantity,date.today().isoformat()))
        if purchase_price is not None:
            new_cost = purchase_price / quantity
            if current <= 1e-9:
                weighted = new_cost
            elif old_cost is None:
                weighted = None
            else:
                weighted = (current * float(old_cost) + purchase_price)/(current + quantity)
            conn.execute("""
                UPDATE materials SET precio_compra=?, coste_unitario=? WHERE id=?
            """, (purchase_price,weighted,material_id))
        return current + quantity


def adjust_material_stock(material_id, counted_stock):
    """Ajusta el stock a un recuento físico; conserva trazabilidad en movimientos."""
    import math
    counted_stock = float(counted_stock)
    if not math.isfinite(counted_stock) or counted_stock < 0:
        raise ValueError("El stock contado debe ser válido y no negativo.")
    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("""
            SELECT m.stock_inicial + COALESCE(SUM(sm.cantidad),0)
            FROM materials m LEFT JOIN stock_movements sm ON sm.material_id=m.id
            WHERE m.id=? GROUP BY m.id
        """, (material_id,)).fetchone()
        if row is None:
            raise ValueError("El material no existe.")
        difference = counted_stock - float(row[0])
        if abs(difference) > 1e-9:
            conn.execute("""
                INSERT INTO stock_movements(material_id,production_id,cantidad,tipo,fecha)
                VALUES (?,NULL,?,'ajuste',?)
            """, (material_id,difference,date.today().isoformat()))
        return difference


def edit_material(material_id, name, category, colors, size, location, status,
                  image_url, unit_cost=None):
    """Edita datos descriptivos; no modifica cantidades ni unidad de medida."""
    import math
    if not name.strip():
        raise ValueError("El nombre no puede estar vacío.")
    if unit_cost is not None:
        unit_cost = float(unit_cost)
        if not math.isfinite(unit_cost) or unit_cost < 0:
            raise ValueError("El coste unitario debe ser válido y no negativo.")
    with get_connection() as conn:
        result = conn.execute("""
            UPDATE materials SET nombre=?,categoria=?,colores=?,medidas_tamano=?,
                ubicacion=?,estado=?,imagen_url=?,coste_unitario=? WHERE id=?
        """, (name.strip(),category.strip(),colors.strip(),size.strip(),
              location.strip(),status.strip(),image_url.strip(),unit_cost,material_id))
        if result.rowcount != 1:
            raise ValueError("El material ya no existe.")


def get_recent_material_movements(limit=30):
    with get_connection() as conn:
        return conn.execute("""
            SELECT sm.fecha,m.referencia,m.nombre,sm.tipo,sm.cantidad,m.unidad
            FROM stock_movements sm JOIN materials m ON m.id=sm.material_id
            ORDER BY sm.id DESC LIMIT ?
        """, (limit,)).fetchall()
