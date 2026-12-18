
import streamlit as st
import pandas as pd

from queries import get_materials_with_stock, get_available_materials

# ==========================================
# CONFIGURACIÓN DE LA APLICACIÓN
# ==========================================

st.set_page_config(
    page_title="Freebie Manager",
    page_icon="🦋",
    layout="wide"
)

# Encabezado
st.title("🦋 Freebie Manager")
st.write("Gestión de materiales para freebies hechos a mano.")


# ==========================================
# NAVEGACIÓN PRINCIPAL
# ==========================================

section = st.sidebar.radio(
    "Navegación",
    ["📦 Inventario", "🧵 Fabricaciones"]
)


# ==========================================
# SECCIÓN 1: INVENTARIO
# ==========================================

if section == "📦 Inventario":

    # Consultar materiales desde SQLite
    materials = get_materials_with_stock()

    # Columnas de nuestra consulta

    columns = [
        "ID",
        "Referencia",
        "Nombre",
        "Categoría",
        "Unidad",
        "Stock inicial",
        "Movimientos",
        "Stock disponible",
        "Ubicación",
        "Imagen"
    ]


    # Convertir los resultados en DataFrame
    df = pd.DataFrame(materials, columns=columns)

    # Encabezado del inventario
    st.subheader("📦 Inventario de materiales")

    st.metric("Materiales registrados", len(df))


    # ======================================
    # FILTRO POR CATEGORÍA
    # ======================================

    categories = ["Todas"] + sorted(
        df["Categoría"].dropna().unique().tolist()
    )

    selected_category = st.selectbox(
        "Filtrar por categoría",
        options=categories
    )

    if selected_category == "Todas":
        filtered_df = df
    else:
        filtered_df = df[
            df["Categoría"] == selected_category
        ]


    # ======================================
    # BUSCADOR DE MATERIALES
    # ======================================

    search_text = st.text_input(
        "🔎 Buscar material",
        placeholder="Nombre o referencia..."
    )

    if search_text:
        filtered_df = filtered_df[
            filtered_df["Nombre"].str.contains(
                search_text,
                case=False,
                na=False,
                regex=False
            )
            |
            filtered_df["Referencia"].str.contains(
                search_text,
                case=False,
                na=False,
                regex=False
            )
        ]


    # ======================================
    # TABLA DEL INVENTARIO
    # ======================================

    st.caption(
        f"🔎 Mostrando {len(filtered_df)} "
        f"de {len(df)} materiales"
    )

    st.dataframe(
        filtered_df,
        width="stretch",
        hide_index=True
    )


    # ======================================
    # CATÁLOGO VISUAL DE MATERIALES
    # ======================================

    st.subheader("🦋 Catálogo de materiales")

    if filtered_df.empty:
        st.info("No se encontraron materiales.")

    for _, material in filtered_df.iterrows():

        with st.expander(
            f"{material['Nombre']} "
            f"({material['Referencia']})"
        ):

            col_image, col_info = st.columns([1, 2])

            image_url = material["Imagen"]

            # Columna izquierda: fotografía
            with col_image:

                if pd.notna(image_url) and image_url:

                    if "/d/" in image_url:

                        file_id = (
                            image_url.split("/d/")[1]
                            .split("/")[0]
                        )

                        direct_url = (
                            "https://drive.google.com/uc"
                            f"?export=view&id={file_id}"
                        )

                        st.image(
                            direct_url,
                            width="stretch"
                        )

                    st.link_button(
                        "📸 Ver en Drive",
                        image_url
                    )

                else:
                    st.info("Sin fotografía disponible")

            # Columna derecha: información
            with col_info:

                st.write(
                    f"**Categoría:** {material['Categoría']}"
                )

                st.write(
                    f"**Stock inicial:** "
                    f"{material['Stock inicial']:g} "
                    f"{material['Unidad']}"
                )

                st.write(
                    f"**Ubicación:** {material['Ubicación']}"
                )

                st.write(
                    f"**Stock disponible:** "
                    f"{material['Stock disponible']:g} "
                    f"{material['Unidad']}"
                )


# ==========================================
# SECCIÓN 2: FABRICACIONES
# ==========================================

elif section == "🧵 Fabricaciones":
    st.subheader("🧵 Registrar fabricación")

    # Datos generales de la fabricación
    st.markdown("### 📝 Datos del freebie")

    production_name = st.text_input(
        "Nombre del freebie",
        placeholder="Ej. Llavero BTS Purple"
    )

    production_code = st.text_input(
        "Código del freebie",
        placeholder="Ej. BTS-PUR-001"
    )

    production_quantity = st.number_input(
        "Unidades fabricadas",
        min_value=1,
        value=1,
        step=1
    )

    save_as_design = st.checkbox(
        "🎨 Guardar también como diseño reutilizable"
    )

    st.divider()

    available_materials = get_available_materials()

    # Lista temporal de materiales para la fabricación
    if "production_materials" not in st.session_state:
        st.session_state.production_materials = []

    # Crear un diccionario para identificar los materiales
    materials_dict = {
        material[0]: material
        for material in available_materials
    }

    # Selector de materiales
    selected_material_id = st.selectbox(
        "Selecciona un material",
        options=list(materials_dict.keys()),
        format_func=lambda material_id: (
            f"{materials_dict[material_id][2]} "
            f"({materials_dict[material_id][1]})"
        ),
        index=None,
        placeholder="Elige un material..."
    )

        # Mostrar información del material seleccionado
    if selected_material_id is not None:

        selected_material = materials_dict[selected_material_id]

        # Crear dos columnas: imagen e información
        col_image, col_info = st.columns([1, 2])

        # ======================================
        # FOTOGRAFÍA DEL MATERIAL
        # ======================================

        with col_image:

            image_url = selected_material[5]

            if image_url:

                if "/d/" in image_url:

                    file_id = (
                        image_url.split("/d/")[1]
                        .split("/")[0]
                    )

                    direct_url = (
                        "https://drive.google.com/uc"
                        f"?export=view&id={file_id}"
)

                    st.image(
                        direct_url,
                        width="stretch"
                    )

                st.link_button(
                    "📸 Ver en Drive",
                    image_url
                )

            else:
                st.info("Sin fotografía disponible")

        # ======================================
        # INFORMACIÓN DEL MATERIAL
        # ======================================

        with col_info:

            st.write(f"**Material:** {selected_material[2]}")
            st.write(f"**Referencia:** {selected_material[1]}")

            st.metric(
                "📦 Stock disponible",
                f"{selected_material[4]:g} {selected_material[3]}"
            )
            
            # Cantidad de material utilizada
            consumed_quantity = st.number_input(
                "Cantidad utilizada",
                min_value=0.0,
                max_value=float(selected_material[4]),
                value=0.0,
                step=1.0,
                help="Cantidad de material que se utilizará en la fabricación."
            )

            if consumed_quantity > 0:
                st.success(
                    f"Se utilizarán {consumed_quantity:g} "
                    f"{selected_material[3]} de este material."
                )  

            # Añadir material a la fabricación
            if st.button("➕ Añadir material"):

                if consumed_quantity > 0:

                    st.session_state.production_materials.append({
                        "material_id": selected_material_id,
                        "nombre": selected_material[2],
                        "cantidad": consumed_quantity,
                        "unidad": selected_material[3]
                    })

                    st.success("Material añadido a la fabricación.")

                else:
                    st.warning("Introduce una cantidad mayor que cero.")

                # ======================================
                # MATERIALES AÑADIDOS A LA FABRICACIÓN
                # ======================================


                    # MATERIALES AÑADIDOS A LA FABRICACIÓN

                st.subheader("📋 Materiales de la fabricación")

                if st.session_state.production_materials:

                    df_production = pd.DataFrame(
                        st.session_state.production_materials
                    )

                    st.dataframe(
                        df_production[
                            ["nombre", "cantidad", "unidad"]
                        ],
                        hide_index=True,
                        width="stretch"
                    )

                else:
                    st.info("Todavía no has añadido materiales.")

