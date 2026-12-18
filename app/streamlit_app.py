"""Freebie Manager | Interfaz Streamlit.

Estado: inventario y registro transaccional de fabricaciones.
Los diseños pueden crearse opcionalmente al guardar.
"""

import pandas as pd
from pathlib import Path
import uuid
from datetime import date
import streamlit as st

from queries import (
    get_available_materials, get_materials_with_stock,
    save_production, get_recent_productions,
    get_design_catalog, get_design_recipe, update_design_image, manufacture_design,
    get_deliverable_designs, register_design_delivery, get_recent_deliveries,
    get_material_detail, create_material, replenish_material, adjust_material_stock,
    edit_material, get_recent_material_movements,
)
from database import create_tables, BASE_DIR

# Migración segura del esquema antes de consultar las tablas.
create_tables()


# ============================================================
# 1. CONFIGURACIÓN Y NAVEGACIÓN
# ============================================================
st.set_page_config(page_title="Freebie Manager", page_icon="🦋", layout="wide")
st.title("🦋 Freebie Manager")
st.write("Gestión de materiales para freebies hechos a mano.")

section = st.sidebar.radio("Navegación", ["📦 Inventario", "🧵 Fabricaciones", "🎨 Diseños", "🎁 Entregas"])


# ============================================================
# 2. FUNCIONES AUXILIARES
# ============================================================
def show_drive_image(image_url):
    """Intenta mostrar la foto y conserva el enlace a Drive.

    PENDIENTE: resolver la visualización de algunas fotos de Google Drive.
    """
    if not isinstance(image_url, str) or not image_url.strip():
        st.info("Sin fotografía disponible")
        return

    if "/d/" in image_url:
        file_id = image_url.split("/d/")[1].split("/")[0]
        thumbnail_url = f"https://drive.google.com/thumbnail?id={file_id}&sz=w400"
        st.image(thumbnail_url, width="stretch")

    st.link_button("📸 Ver en Drive", image_url)


def remove_material(index):
    """Elimina una fila de la lista temporal, sin tocar SQLite."""
    st.session_state.production_materials.pop(index)


# ============================================================
# 3. INVENTARIO
# ============================================================
if section == "📦 Inventario":
    materials = get_materials_with_stock()
    columns = [
        "ID", "Referencia", "Nombre", "Categoría", "Unidad",
        "Stock inicial", "Movimientos", "Stock disponible",
        "Ubicación", "Imagen",
    ]
    df = pd.DataFrame(materials, columns=columns)

    st.subheader("📦 Inventario de materiales")
    st.metric("Materiales registrados", len(df))
    tab_view, tab_new, tab_manage = st.tabs([
        "📋 Consultar inventario", "➕ Nuevo material", "📥 Gestionar existencias"
    ])

    # --------------------------------------------------------
    # CONSULTA: filtros, tabla y catálogo visual existentes
    # --------------------------------------------------------
    with tab_view:
        categories = ["Todas"] + sorted(df["Categoría"].dropna().unique().tolist())
        selected_category = st.selectbox("Filtrar por categoría", options=categories)
        filtered_df = df if selected_category == "Todas" else df[df["Categoría"] == selected_category]
        search_text = st.text_input("🔎 Buscar material", placeholder="Nombre o referencia...")
        if search_text:
            name_matches = filtered_df["Nombre"].str.contains(
                search_text, case=False, na=False, regex=False
            )
            reference_matches = filtered_df["Referencia"].str.contains(
                search_text, case=False, na=False, regex=False
            )
            filtered_df = filtered_df[name_matches | reference_matches]
        st.caption(f"🔎 Mostrando {len(filtered_df)} de {len(df)} materiales")
        st.dataframe(filtered_df, width="stretch", hide_index=True)
        st.subheader("🦋 Catálogo de materiales")
        if filtered_df.empty:
            st.info("No se encontraron materiales.")
        for _, material in filtered_df.iterrows():
            with st.expander(f"{material['Nombre']} ({material['Referencia']})"):
                col_image, col_info = st.columns([1, 2])
                with col_image:
                    show_drive_image(material["Imagen"])
                with col_info:
                    st.write(f"**Categoría:** {material['Categoría']}")
                    st.write(f"**Stock inicial:** {material['Stock inicial']:g} {material['Unidad']}")
                    st.write(f"**Ubicación:** {material['Ubicación']}")
                    st.write(f"**Stock disponible:** {material['Stock disponible']:g} {material['Unidad']}")

    # --------------------------------------------------------
    # ALTA: referencia única y coste unitario estimado
    # --------------------------------------------------------
    with tab_new:
        st.markdown("### ➕ Registrar material nuevo")
        st.caption("Si ya tienes este material, usa la pestaña Gestionar existencias.")
        with st.form("new_material_form", clear_on_submit=True):
            reference = st.text_input("Referencia única *", placeholder="Ej. CORD-RED-001")
            name = st.text_input("Nombre *", placeholder="Ej. Cordón rojo de nailon")
            category = st.text_input("Categoría", placeholder="Ej. Cordones")
            colors = st.text_input("Colores", placeholder="Ej. Rojo")
            size = st.text_input("Medidas / tamaño", placeholder="Ej. 0,8 mm")
            unit = st.selectbox("Unidad de medida *", ["piezas", "metros", "gramos", "rollos", "paquetes", "otros"])
            if unit == "otros":
                unit = st.text_input("Especifica la unidad *")
            quantity = st.number_input("Cantidad inicial", min_value=0.0, value=0.0, step=1.0)
            price_known = st.checkbox("Conozco el precio total de esta compra")
            purchase_price = st.number_input("Precio total (€)", min_value=0.0, value=0.0, step=0.1, disabled=not price_known)
            location = st.text_input("Ubicación", placeholder="Ej. Caja 006")
            status = st.selectbox("Estado", ["Disponible", "Reservado", "Agotado", "Otro"])
            image_url = st.text_input("Enlace a fotografía (opcional)")
            if price_known and quantity > 0:
                st.caption(f"Coste estimado por {unit}: {purchase_price / quantity:.4f} €")
            submitted = st.form_submit_button("💾 Registrar material", type="primary")
        if submitted:
            try:
                create_material(reference, name, category, colors, size, unit, quantity,
                                purchase_price if price_known else None,
                                location, status, image_url)
            except Exception as exc:
                st.error(f"No se ha podido crear el material: {exc}")
            else:
                st.success("✅ Material registrado. Actualizando inventario...")
                st.rerun()

    # --------------------------------------------------------
    # EXISTENCIAS: reponer, ajustar y editar sin borrar historial
    # --------------------------------------------------------
    with tab_manage:
        st.markdown("### 📥 Gestionar un material existente")
        if df.empty:
            st.info("Primero registra un material.")
        else:
            options = {int(row["ID"]): row for _, row in df.iterrows()}
            material_id = st.selectbox(
                "Selecciona un material", list(options), index=None,
                format_func=lambda mid: f"{options[mid]['Nombre']} ({options[mid]['Referencia']})",
                placeholder="Elige un material...",
            )
            if material_id is not None:
                detail = get_material_detail(material_id)
                (mid, ref, mat_name, category, colors, size, unit, location,
                 status, purchase_price, unit_cost, image_url, available) = detail
                st.metric("📦 Stock disponible", f"{available:g} {unit}")
                operation = st.radio("¿Qué quieres hacer?", [
                    "📥 Reponer stock", "🧮 Ajustar inventario", "✏️ Editar ficha"
                ], horizontal=True)

                if operation == "📥 Reponer stock":
                    with st.form(f"replenish_{mid}"):
                        received = st.number_input(f"Cantidad recibida ({unit})", min_value=0.01, value=1.0, step=1.0)
                        price_known = st.checkbox("Indicar precio total de la reposición")
                        paid = st.number_input("Precio total (€)", min_value=0.0, value=0.0, step=0.1, disabled=not price_known)
                        st.write(f"**Stock después:** {available + received:g} {unit}")
                        confirm = st.checkbox("Confirmo que he recibido este material")
                        submitted = st.form_submit_button("📥 Guardar reposición", type="primary")
                    if submitted:
                        if not confirm:
                            st.warning("Marca la confirmación antes de guardar.")
                        else:
                            try:
                                replenish_material(mid, received, paid if price_known else None)
                            except Exception as exc:
                                st.error(f"No se ha podido reponer: {exc}")
                            else:
                                st.success("✅ Reposición registrada.")
                                st.rerun()

                elif operation == "🧮 Ajustar inventario":
                    st.caption("Úsalo tras contar físicamente el material. Se registra la diferencia, sin borrar movimientos.")
                    with st.form(f"adjust_{mid}"):
                        counted = st.number_input(f"Cantidad real contada ({unit})", min_value=0.0,
                                                  value=float(max(available, 0)), step=1.0)
                        st.write(f"**Diferencia:** {counted - available:+g} {unit}")
                        confirm = st.checkbox("Confirmo que he contado físicamente el material")
                        submitted = st.form_submit_button("🧮 Guardar ajuste")
                    if submitted:
                        if not confirm:
                            st.warning("Marca la confirmación antes de guardar.")
                        else:
                            try:
                                adjust_material_stock(mid, counted)
                            except Exception as exc:
                                st.error(f"No se ha podido ajustar: {exc}")
                            else:
                                st.success("✅ Ajuste registrado.")
                                st.rerun()

                else:
                    st.caption("La referencia y la unidad se mantienen para proteger las recetas y movimientos existentes.")
                    with st.form(f"edit_{mid}"):
                        new_name = st.text_input("Nombre", value=mat_name or "")
                        new_category = st.text_input("Categoría", value=category or "")
                        new_colors = st.text_input("Colores", value=colors or "")
                        new_size = st.text_input("Medidas / tamaño", value=size or "")
                        new_location = st.text_input("Ubicación", value=location or "")
                        new_status = st.text_input("Estado", value=status or "")
                        new_image = st.text_input("Enlace a fotografía", value=image_url or "")
                        cost_known = st.checkbox("Indicar coste por unidad", value=unit_cost is not None)
                        new_cost = st.number_input("Coste unitario (€)", min_value=0.0,
                                                   value=float(unit_cost or 0), step=0.01,
                                                   disabled=not cost_known)
                        submitted = st.form_submit_button("💾 Guardar cambios")
                    if submitted:
                        try:
                            edit_material(mid, new_name, new_category, new_colors,
                                          new_size, new_location, new_status, new_image,
                                          new_cost if cost_known else None)
                        except Exception as exc:
                            st.error(f"No se ha podido editar: {exc}")
                        else:
                            st.success("✅ Ficha actualizada.")
                            st.rerun()

        st.divider()
        st.markdown("### 📜 Últimos movimientos de materiales")
        movements = get_recent_material_movements()
        if movements:
            st.dataframe(pd.DataFrame(movements, columns=[
                "Fecha", "Referencia", "Material", "Tipo", "Cantidad", "Unidad"
            ]), hide_index=True, width="stretch")
        else:
            st.info("Todavía no hay movimientos registrados.")


# ============================================================
# 4. FABRICACIONES: PREPARAR UNA PRODUCCIÓN
# ============================================================
elif section == "🧵 Fabricaciones":
    st.subheader("🧵 Registrar fabricación")
    if st.session_state.pop("production_saved", None):
        st.success("✅ Fabricación guardada y stock actualizado.")

    # Datos del freebie que se guardarán al confirmar la producción.
    st.markdown("### 📝 Datos del freebie")
    production_name = st.text_input(
        "Nombre del freebie", placeholder="Ej. Llavero BTS Purple"
    )
    production_code = st.text_input(
        "Código del freebie", placeholder="Ej. BTS-PUR-001"
    )
    production_quantity = st.number_input(
        "Unidades fabricadas", min_value=1, value=1, step=1
    )
    save_as_design = st.checkbox("🎨 Guardar también como diseño reutilizable")

    st.divider()

    # La lista se inicializa UNA SOLA VEZ por sesión de Streamlit.
    if "production_materials" not in st.session_state:
        st.session_state.production_materials = []

    available_materials = get_available_materials()
    materials_dict = {material[0]: material for material in available_materials}

    st.markdown("### 🧶 Materiales necesarios por unidad")
    st.caption(
        "Indica cuánto material lleva UN freebie. El total se calculará "
        "según las unidades fabricadas."
    )

    if not materials_dict:
        st.warning("No hay materiales con stock disponible.")
    else:
        selected_material_id = st.selectbox(
            "Selecciona un material",
            options=list(materials_dict.keys()),
            format_func=lambda material_id: (
                f"{materials_dict[material_id][2]} "
                f"({materials_dict[material_id][1]})"
            ),
            index=None,
            placeholder="Elige un material...",
        )

        if selected_material_id is not None:
            selected_material = materials_dict[selected_material_id]
            col_image, col_info = st.columns([1, 2])

            with col_image:
                show_drive_image(selected_material[5])

            with col_info:
                st.write(f"**Material:** {selected_material[2]}")
                st.write(f"**Referencia:** {selected_material[1]}")
                st.metric(
                    "📦 Stock disponible",
                    f"{selected_material[4]:g} {selected_material[3]}",
                )
                consumed_quantity = st.number_input(
                    "Cantidad utilizada por freebie",
                    min_value=0.0,
                    value=0.0,
                    step=1.0,
                    key=f"consumed_quantity_{selected_material_id}",
                    help="Cantidad para una sola unidad, no para toda la producción.",
                )

                # Añadimos o actualizamos el material en la receta temporal.
                if st.button("➕ Añadir material"):
                    if consumed_quantity <= 0:
                        st.warning("Introduce una cantidad mayor que cero.")
                    else:
                        new_row = {
                            "material_id": selected_material_id,
                            "nombre": selected_material[2],
                            "cantidad": float(consumed_quantity),
                            "unidad": selected_material[3],
                        }
                        existing_index = next(
                            (
                                i for i, row in enumerate(st.session_state.production_materials)
                                if row["material_id"] == selected_material_id
                            ),
                            None,
                        )
                        if existing_index is None:
                            st.session_state.production_materials.append(new_row)
                            st.success("Material añadido a la fabricación.")
                        else:
                            st.session_state.production_materials[existing_index] = new_row
                            st.success("Cantidad del material actualizada.")

    # IMPORTANTE: ESTA TABLA ESTÁ FUERA DEL BOTÓN Y DEL SELECTOR.
    # Así se mantiene visible aunque cambies de material.
    st.divider()
    st.subheader("📋 Materiales de la fabricación")

    if st.session_state.production_materials:
        recipe_df = pd.DataFrame(st.session_state.production_materials)
        preview_df = recipe_df[["nombre", "cantidad", "unidad"]].copy()
        preview_df["total_producción"] = preview_df["cantidad"] * production_quantity
        preview_df = preview_df.rename(
            columns={
                "nombre": "Material",
                "cantidad": "Por unidad",
                "unidad": "Unidad",
                "total_producción": "Total producción",
            }
        )
        st.dataframe(preview_df, hide_index=True, width="stretch")

        st.markdown("**Quitar un material de la lista:**")
        for index, row in enumerate(st.session_state.production_materials):
            left, right = st.columns([5, 1])
            with left:
                st.write(f"{row['nombre']} · {row['cantidad']:g} {row['unidad']} por freebie")
            with right:
                st.button(
                    "🗑️ Quitar",
                    key=f"remove_material_{row['material_id']}",
                    on_click=remove_material,
                    args=(index,),
                )

        if st.button("🧹 Vaciar lista de materiales"):
            st.session_state.production_materials = []
            st.rerun()

        # Comprobar el stock total, no solo el consumo de una unidad.
        shortages = []
        for row in st.session_state.production_materials:
            material = materials_dict.get(row["material_id"])
            if material is None:
                shortages.append(f"{row['nombre']}: material no disponible")
                continue
            total_needed = row["cantidad"] * production_quantity
            if total_needed > float(material[4]) + 1e-9:
                shortages.append(
                    f"{row['nombre']}: necesitas {total_needed:g} "
                    f"{row['unidad']} y tienes {material[4]:g}"
                )

        if shortages:
            st.error("⚠️ No hay stock suficiente para esta producción:")
            for shortage in shortages:
                st.write(f"• {shortage}")
        else:
            st.success("✅ Stock suficiente para la producción prevista.")

        # La operación se ejecuta en una única transacción SQLite.
        # Si algo falla, no se guarda una fabricación a medias.
        if st.button("💾 Guardar fabricación", type="primary", disabled=bool(shortages)):
            try:
                production_id = save_production(
                    name=production_name,
                    code=production_code,
                    units=int(production_quantity),
                    recipe=st.session_state.production_materials,
                    save_as_design=save_as_design,
                )
            except Exception as exc:
                st.error(f"No se ha podido guardar: {exc}")
            else:
                st.session_state.production_materials = []
                st.session_state.production_saved = True
                st.rerun()
    else:
        st.info("Todavía no has añadido materiales.")

    # Historial para comprobar que la fabricación quedó registrada.
    st.divider()
    st.subheader("🗂️ Últimas fabricaciones")
    recent = get_recent_productions()
    if recent:
        st.dataframe(pd.DataFrame(recent, columns=[
            "ID", "Fecha", "Código", "Nombre", "Unidades", "Con diseño"
        ]), hide_index=True, width="stretch")
    else:
        st.info("Todavía no hay fabricaciones guardadas.")

    # PRÓXIMAS FASES:
    # 1. Catálogo de diseños con stock de freebies terminados.
    # 2. Botón «Fabricar más» desde cada diseño.
    # 3. Entregas y salidas de freebies.
    # 4. Coste estimado por unidad (revisando unidades y costes faltantes).


# ============================================================
# 5. DISEÑOS: catálogo visual y fabricación de más unidades
# ============================================================
elif section == "🎨 Diseños":
    st.subheader("🎨 Catálogo de diseños")
    st.caption("El stock muestra freebies terminados. Guardar una receta no suma unidades.")

    if st.session_state.pop("design_manufactured", None):
        st.success("✅ Nuevas unidades fabricadas. Stock actualizado.")
    if st.session_state.pop("design_image_saved", None):
        st.success("📸 Fotografía guardada.")

    designs = get_design_catalog()
    if not designs:
        st.info(
            "Todavía no hay diseños guardados. En 🧵 Fabricaciones, "
            "marca «Guardar también como diseño reutilizable» al guardar una producción."
        )

    for design_id, code, name, image_path, stock, cost, missing_prices in designs:
        with st.expander(f"🦋 {name} · {code} · 📦 {stock:g} disponibles"):
            col_photo, col_details = st.columns([1, 2])

            with col_photo:
                # Las imágenes se guardan en data/design_images, no en Google Drive.
                if image_path:
                    candidate = (BASE_DIR / image_path).resolve()
                    safe_dir = (BASE_DIR / "data" / "design_images").resolve()
                    if candidate.is_file() and candidate.parent == safe_dir:
                        st.image(str(candidate), width="stretch")
                    else:
                        st.info("La fotografía no está disponible en este equipo.")
                else:
                    st.info("Este diseño todavía no tiene fotografía.")

                photo = st.file_uploader(
                    "📸 Añadir o cambiar fotografía",
                    type=["jpg", "jpeg", "png", "webp"],
                    key=f"photo_{design_id}",
                )
                if photo is not None and st.button(
                    "💾 Guardar fotografía", key=f"save_photo_{design_id}"
                ):
                    # No sobrescribir imágenes existentes; guardar solo extensiones permitidas.
                    extension = Path(photo.name).suffix.lower()
                    folder = BASE_DIR / "data" / "design_images"
                    folder.mkdir(parents=True, exist_ok=True)
                    filename = f"design_{design_id}_{uuid.uuid4().hex}{extension}"
                    target = folder / filename
                    if len(photo.getvalue()) > 10 * 1024 * 1024:
                        st.error("La fotografía debe ocupar menos de 10 MB.")
                    else:
                        target.write_bytes(photo.getvalue())
                        update_design_image(design_id, f"data/design_images/{filename}")
                        st.session_state.design_image_saved = True
                        st.rerun()

            with col_details:
                st.write(f"**Nombre:** {name}")
                st.write(f"**Código:** {code}")
                st.metric("📦 Stock disponible", f"{stock:g} unidades")
                if missing_prices:
                    st.warning(
                        f"Falta el precio de {missing_prices} material(es). "
                        "El coste total aún no es fiable."
                    )
                else:
                    st.metric("💰 Coste estimado por unidad", f"{cost:.2f} €")
                    st.write(f"**Valor estimado del stock:** {cost * stock:.2f} €")

            st.markdown("#### 🧶 Materiales por unidad")
            recipe = get_design_recipe(design_id)
            if recipe:
                rows = []
                for mid, mat_name, per_unit, unit, available, unit_cost in recipe:
                    rows.append({
                        "Material": mat_name,
                        "Por unidad": per_unit,
                        "Unidad": unit,
                        "Stock de material": available,
                        "Coste unitario": unit_cost,
                    })
                st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

                st.markdown("#### ➕ Fabricar más")
                units = st.number_input(
                    "Nuevas unidades", min_value=1, value=1, step=1,
                    key=f"new_units_{design_id}",
                )
                shortages = []
                for _, mat_name, per_unit, unit, available, _ in recipe:
                    required = per_unit * units
                    if required > available + 1e-9:
                        shortages.append(
                            f"{mat_name}: necesitas {required:g} {unit}, "
                            f"disponibles {available:g} {unit}"
                        )
                if shortages:
                    st.error("⚠️ Materiales insuficientes para esta fabricación:")
                    for issue in shortages:
                        st.write(f"• {issue}")
                else:
                    st.success(f"Stock suficiente para fabricar {units} unidad(es).")

                # Confirmación explícita: consultar diseños no altera inventario.
                confirm = st.checkbox(
                    "Confirmo que he fabricado estas unidades y quiero descontar materiales",
                    key=f"confirm_design_{design_id}",
                )
                if st.button(
                    "💾 Registrar nueva fabricación",
                    key=f"manufacture_{design_id}",
                    type="primary",
                    disabled=bool(shortages) or not confirm,
                ):
                    try:
                        manufacture_design(design_id, int(units))
                    except Exception as exc:
                        st.error(f"No se ha podido registrar la fabricación: {exc}")
                    else:
                        st.session_state.design_manufactured = True
                        st.rerun()
            else:
                st.warning("Este diseño no tiene receta. No se puede fabricar todavía.")

    # PRÓXIMA FASE: registrar regalos y entregas para descontar freebies terminados.


# ============================================================
# 6. ENTREGAS: regalos y salidas de freebies terminados
# ============================================================
elif section == "🎁 Entregas":
    st.subheader("🎁 Registrar entrega")
    st.caption(
        "Las entregas descuentan unidades terminadas del diseño. "
        "No descuentan materiales del inventario por segunda vez."
    )

    if st.session_state.pop("delivery_saved", False):
        st.success("✅ Entrega registrada. Stock del diseño actualizado.")

    deliverable = get_deliverable_designs()
    if not deliverable:
        st.info("Todavía no hay diseños con freebies disponibles para entregar.")
    else:
        options = {row[0]: row for row in deliverable}
        design_id = st.selectbox(
            "Diseño que vas a entregar",
            options=list(options),
            format_func=lambda key: (
                f"{options[key][2]} ({options[key][1]}) · "
                f"{options[key][4]:g} disponibles"
            ),
            index=None,
            placeholder="Selecciona un diseño...",
        )
        if design_id is not None:
            chosen = options[design_id]
            available = int(chosen[4])
            st.metric("📦 Stock disponible", f"{available} unidades")
            with st.form("register_delivery_form", clear_on_submit=False):
                quantity = st.number_input(
                    "Unidades entregadas", min_value=1, max_value=available,
                    value=1, step=1,
                )
                delivery_date = st.date_input("Fecha de entrega", value=date.today())
                recipient = st.text_input(
                    "Destinatario (opcional)", placeholder="Ej. Comadre ARMY"
                )
                notes = st.text_area(
                    "Observaciones (opcional)", placeholder="Ej. Regalo en el cine"
                )
                st.write(f"**Stock después de entregar:** {available - quantity} unidades")
                confirmed = st.checkbox(
                    "Confirmo que he entregado estas unidades y quiero descontarlas"
                )
                submitted = st.form_submit_button(
                    "🎁 Guardar entrega", type="primary"
                )
            if submitted:
                if not confirmed:
                    st.warning("Marca la confirmación antes de guardar la entrega.")
                else:
                    try:
                        register_design_delivery(
                            design_id, int(quantity), delivery_date, recipient, notes
                        )
                    except Exception as exc:
                        st.error(f"No se ha podido guardar la entrega: {exc}")
                    else:
                        st.session_state.delivery_saved = True
                        st.rerun()

    st.divider()
    st.markdown("### 📜 Historial de entregas")
    deliveries = get_recent_deliveries()
    if deliveries:
        df_deliveries = pd.DataFrame(deliveries, columns=[
            "Fecha", "Código", "Diseño", "Unidades", "Destinatario", "Observaciones"
        ])
        st.dataframe(df_deliveries, hide_index=True, width="stretch")
    else:
        st.info("Aún no se ha registrado ninguna entrega.")

    st.caption(
        "Pendiente: entregas de freebies fabricados sin diseño reutilizable."
    )
