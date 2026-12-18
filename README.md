# 🦋 Freebie Manager

### Inventario de materiales, producción artesanal y gestión de freebies

**Estado:** 🟡 MVP v1.0 en validación funcional  
**Tipo:** Proyecto personal · Portfolio Data Analytics  
**Autora:** AMRA

---

## 💜 Sobre el proyecto

Freebie Manager nace de una necesidad personal: organizar y visualizar los materiales que utilizo para crear *freebies*, pequeños regalos artesanales destinados principalmente a eventos y encuentros de la comunidad BTS/ARMY.

Con el tiempo fui acumulando cuentas, borlas, cordones, anillas y otros accesorios, y resultaba complicado recordar qué materiales tenía, dónde estaban guardados y qué podía crear con ellos.

La idea inicial fue construir un inventario visual que facilitara la consulta de materiales y ayudara a aprovechar los recursos disponibles. El proyecto evolucionó hacia una aplicación local para **registrar compras y existencias, fabricar freebies, conservar diseños reutilizables y gestionar entregas**. El cálculo de costes y el análisis de datos complementan esa gestión.

## 🎯 Objetivos

- Centralizar materiales, cantidades, ubicaciones y referencias.
- Registrar nuevos materiales, reposiciones y ajustes de inventario.
- Consultar y buscar materiales mediante filtros.
- Registrar fabricaciones y descontar automáticamente sus consumos.
- Guardar diseños reutilizables con recetas por unidad.
- Consultar existencias de freebies terminados y fabricar más desde un diseño.
- Registrar regalos y entregas sin descontar materiales por segunda vez.
- Estimar costes por diseño a partir de los precios de materiales.
- Utilizar los datos generados para futuros análisis de inventario y producción.

## 🛠️ Tecnologías

| Tecnología | Uso |
|---|---|
| Python | Lógica de la aplicación |
| SQLite / SQL | Almacenamiento relacional, consultas y movimientos |
| Streamlit | Interfaz web local |
| Pandas | Preparación de datos y tablas en la interfaz |
| Excel y CSV | Fuente inicial del inventario |
| Jupyter Notebook | Exploración, limpieza y documentación |
| Git y GitHub | Control de versiones |

**Posibles ampliaciones:** Plotly y dashboards de análisis. No forman parte del MVP actual.

## 📊 Dataset inicial

El proyecto partió de un inventario personal en Excel:

- **29 referencias** de materiales.
- **5 categorías**: cuentas (20), anillas (4), borlas (3), bolsas (1) y cordones (1).
- **7 ubicaciones** de almacenamiento.
- **3 unidades** de inventario: piezas, gramos y metros.
- **29 enlaces** a fotografías en Google Drive.

Los archivos originales del inventario y la base de datos personal no se publican en el repositorio.

## 🧪 Desarrollo del proyecto

### ✅ Fase 1. Exploración inicial

**Notebook:** `01_inventory_exploration.ipynb`

Se importó el Excel y se revisaron dimensiones, tipos de datos, valores nulos, referencias duplicadas, stock inicial, categorías, ubicaciones, unidades, enlaces de fotografías y costes.

**Resultados documentados en la exploración:**

- 0 referencias duplicadas.
- 0 materiales sin stock inicial asignado.
- 0 cantidades iniciales negativas.
- 0 enlaces a fotografías ausentes o duplicados.
- 0 inconsistencias de precios detectadas en las comprobaciones realizadas.
- 0 diferencias de costes unitarios superiores a 0,01 €.

La exploración no modificó el Excel original.

### ✅ Fase 2. Limpieza y preparación

**Notebook:** `02_inventory_cleaning.ipynb`

Se eliminaron columnas innecesarias, normalizaron nombres, revisaron tipos, validaron unidades y cantidades, y preparó el inventario para su importación.

**Dataset generado:** `data/freebie_inventory_clean.csv` (privado).

**Resultados documentados:** 29 materiales, 12 columnas, sin referencias duplicadas o vacías, sin cantidades negativas y sin unidades no reconocidas.

### 🟡 Fase 3. MVP con SQLite y Streamlit

Se implementó una aplicación local con cuatro módulos principales. **El desarrollo está realizado; la validación completa con el inventario personal sigue pendiente.**

| Módulo | Funcionalidades implementadas |
|---|---|
| 📦 Inventario | Consulta, búsqueda, filtros, alta de materiales, reposiciones, ajustes y edición de fichas |
| 🧵 Fabricaciones | Nombre, código, unidades, receta por unidad, cálculo de consumos, validación de stock y registro |
| 🎨 Diseños | Catálogo, fotografía propia, receta reutilizable, stock de producto terminado, coste estimado y opción de fabricar más |
| 🎁 Entregas | Registro de cantidades, fecha, destinatario opcional, observaciones e historial |

### 🔄 Flujo de datos y existencias

1. **Entrada:** se crea un material o se registra una reposición.
2. **Fabricación:** se seleccionan materiales por unidad y una cantidad de freebies; se comprueba disponibilidad y se registran consumos negativos.
3. **Diseño:** opcionalmente se conserva una receta reutilizable. Guardar un diseño **no crea stock**.
4. **Nueva fabricación desde diseño:** se reutiliza la receta, se descuentan materiales y aumentan las unidades terminadas.
5. **Entrega:** se descuentan unidades del freebie terminado, **sin descontar otra vez los materiales**.

**Stock de material** = stock inicial + suma de movimientos de material.  
**Stock de un diseño** = unidades fabricadas vinculadas − unidades entregadas.  
**Coste estimado por unidad** = suma de cantidades de receta × coste unitario actual de cada material.

Los costes son **estimaciones de materiales**, no incluyen mano de obra ni otros gastos. Si falta el precio de algún material, la estimación puede estar incompleta. Los materiales medidos en gramos o metros requieren cantidades y unidades coherentes.

## 🗃️ Modelo de datos

| Tabla | Responsabilidad |
|---|---|
| `materials` | Fichas y stock inicial de materiales |
| `stock_movements` | Entradas, consumos y ajustes |
| `productions` | Lotes fabricados y vínculo opcional con diseños |
| `production_materials` | Materiales y cantidades utilizadas en cada lote |
| `designs` | Catálogo de modelos reutilizables |
| `design_materials` | Recetas de materiales por unidad |
| `freebie_deliveries` | Salidas de freebies terminados |

Las operaciones que modifican existencias se diseñaron para conservar el historial mediante movimientos. El esquema se crea o amplía desde `app/database.py`.

## 📁 Estructura principal

```text
freebie-manager/
├── app/
│   ├── database.py          # Conexión, tablas y migraciones
│   ├── import_inventory.py  # Importación inicial desde CSV
│   ├── queries.py           # Consultas y operaciones de negocio
│   └── streamlit_app.py     # Interfaz Streamlit
├── data/                    # Datos locales y fotografías (privados)
├── notebooks/
│   ├── 01_inventory_exploration.ipynb
│   └── 02_inventory_cleaning.ipynb
├── .gitignore
└── README.md
```

> El contenido real de `data/` puede incluir `freebie_manager.db`, archivos de inventario y fotografías. Estos archivos personales deben mantenerse fuera del control de versiones.

## 🚀 Ejecución local

Desde la carpeta raíz del proyecto, con Python instalado:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install streamlit pandas
python app/database.py
python -m streamlit run app/streamlit_app.py
```

En Windows, si PowerShell no permite activar el entorno virtual, puede utilizarse directamente `.\.venv\Scripts\python.exe` en los comandos.

**Importante:** crear las tablas no importa automáticamente el inventario privado. Para reproducir los datos iniciales se necesita el CSV local y el proceso de importación correspondiente. Una instalación nueva puede comenzar con el inventario vacío.

## 🔐 Privacidad y copias de seguridad

- La base de datos SQLite contiene el inventario personal y se conserva localmente.
- Los archivos originales de Excel/CSV y las fotografías privadas no deben subirse al repositorio público.
- Antes de probar altas, fabricaciones, ajustes o entregas, crear una copia de `data/freebie_manager.db`.
- Los enlaces de Google Drive pueden requerir permisos y no siempre permiten mostrar miniaturas dentro de Streamlit.

## 🧪 Validación pendiente

La interfaz principal ya se ha revisado visualmente, pero **no se declara aún validado el circuito completo sobre la base de datos personal**. La siguiente prueba funcional debe comprobar:

- Alta de un material y reposición de uno existente.
- Fabricación con varios materiales y cantidades por unidad.
- Descuento correcto del stock de materiales.
- Creación de un diseño y consulta de su stock y coste.
- Nueva fabricación desde el diseño.
- Entrega de una unidad y reducción del stock terminado.
- Persistencia tras reiniciar Streamlit y comportamiento ante errores.

## 🔮 Mejoras futuras

- Resolver la visualización de algunas fotografías de Google Drive.
- Mejorar la gestión y presentación de imágenes de materiales y diseños.
- Revisar costes y unidades complejas, especialmente gramos.
- Ampliar el seguimiento de fabricaciones sin diseño asociado.
- Añadir indicadores, gráficos y análisis de compras, consumo, costes y entregas.
- Mejorar pruebas automatizadas y experiencia visual.

---

**AMRA's Project Lab** 💜  
*Learning by building. Driven by curiosity.*
