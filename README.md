
# 📦 Freebie Manager

### Gestión visual de inventario, creaciones artesanales y análisis de datos

**Estado:** 🚧 En desarrollo  
**Tipo:** Proyecto personal | Portfolio Data Analytics  
**Autora:** AMRA

---

## 💜 Sobre el proyecto

Freebie Manager nace de una necesidad personal: organizar y visualizar los materiales que utilizo para crear *freebies*, pequeños regalos artesanales destinados principalmente a eventos y encuentros de la comunidad BTS/ARMY.

Con el tiempo fui acumulando cuentas, borlas, cordones, anillas y otros accesorios, y resultaba complicado recordar qué materiales tenía, dónde estaban guardados y qué podía crear con ellos.

La idea inicial fue construir un inventario visual que facilitara la consulta de materiales y ayudara a aprovechar los recursos disponibles.

A partir de esta necesidad, el proyecto evolucionó hacia una aplicación de gestión que permitirá organizar materiales, diseñar creaciones, controlar existencias y preparar regalos personalizados.

El cálculo de costes y el análisis de datos se incorporan como funcionalidades complementarias.

## 🎯 Objetivos

### Objetivo principal

Desarrollar una aplicación en Python que permita gestionar materiales de manualidades mediante un inventario visual, facilitando su consulta, organización y utilización en nuevas creaciones.

### Objetivos específicos

- Centralizar la información de los materiales.
- Consultar fotografías, cantidades y ubicaciones.
- Buscar materiales mediante filtros.
- Crear y guardar diseños de freebies.
- Registrar unidades fabricadas y sus variantes.
- Controlar el consumo y las existencias.
- Organizar freebies terminados.
- Preparar regalos personalizados.
- Identificar materiales pendientes de comprar.
- Calcular costes de producción.
- Analizar inventario, consumo y producción.

Estas funcionalidades se incorporarán progresivamente.

## 🛠️ Tecnologías

| Tecnología | Aplicación |
|---|---|
| Python | Procesamiento de datos y desarrollo |
| Pandas | Exploración, limpieza y transformación |
| Jupyter Notebook | Análisis y documentación |
| Excel | Fuente inicial de datos |
| Git y GitHub | Control de versiones |
| SQL / SQLite | Base de datos prevista |
| Streamlit | Interfaz visual prevista |
| Plotly | Visualizaciones previstas |

## 📊 Dataset inicial

El proyecto parte de un inventario personal de materiales elaborado en Excel.

### Características

- 29 referencias de materiales.
- 5 categorías.
- 7 ubicaciones de almacenamiento.
- 3 unidades de inventario: piezas, gramos y metros.
- 29 enlaces a fotografías almacenadas en Google Drive.

### Categorías

| Categoría | Referencias |
|---|---:|
| Cuentas | 20 |
| Anillas | 4 |
| Borlas | 3 |
| Bolsas | 1 |
| Cordones | 1 |
| **Total** | **29** |

El archivo Excel original no se publica en el repositorio.

## 🧪 Desarrollo del proyecto

### ✅ Fase 1. Exploración inicial del inventario

**Notebook:** `01_inventory_exploration.ipynb`

Se ha realizado una primera exploración del inventario utilizando Python y Pandas.

Actividades realizadas:

- Importación del archivo Excel.
- Exploración de dimensiones y tipos de datos.
- Identificación de valores nulos.
- Revisión de columnas adicionales.
- Comprobación de referencias duplicadas.
- Creación de una columna de stock inicial.
- Validación de cantidades y precios.
- Análisis de categorías y ubicaciones.
- Revisión de unidades de inventario.
- Comprobación de enlaces a fotografías.
- Validación de costes unitarios.

**Resultados:**

- 0 referencias duplicadas.
- 0 materiales sin stock inicial asignado.
- 0 cantidades iniciales negativas.
- 0 enlaces a fotografías ausentes.
- 0 enlaces duplicados.
- 0 inconsistencias de precios detectadas en las comprobaciones realizadas.
- 0 diferencias de costes unitarios superiores a 0,01 €.

La exploración se ha realizado sin modificar el Excel original.


### ✅ Fase 2. Limpieza y preparación de datos

**Notebook:** `02_inventory_cleaning.ipynb`

Se ha completado la preparación del inventario inicial para su futura integración en Freebie Manager Mini.

Actividades realizadas:

- Eliminación de columnas innecesarias.
- Normalización y simplificación de nombres.
- Revisión de tipos de datos.
- Aplicación de la regla de stock inicial.
- Preparación de cantidades para consumos decimales.
- Validación de unidades de inventario.
- Selección de los campos necesarios para la aplicación.
- Exportación del inventario preparado a CSV.

**Resultados:**

- 29 materiales preparados.
- 12 columnas seleccionadas.
- 0 referencias duplicadas.
- 0 referencias vacías.
- 0 materiales sin stock inicial.
- 0 cantidades negativas.
- 0 unidades no reconocidas.

**Dataset generado:** `data/freebie_inventory_clean.csv`

El archivo contiene datos privados y no se publica en GitHub.

### 🚧 Fase 3. Freebie Manager Mini v0.1

Próximo objetivo: desarrollar una primera aplicación funcional utilizando SQLite y Streamlit.

Funcionalidades previstas:

- Consultar el inventario.
- Registrar fabricaciones.
- Descontar materiales utilizados.
- Consultar movimientos de stock.

Las funcionalidades adicionales se incorporarán progresivamente.


### 🔮 Futuras fases

- Gestión de diseños y creaciones.
- Registro de fabricación y movimientos de stock.
- Gestión de regalos y destinatarios.
- Planificación de compras y reservas.
- Desarrollo del catálogo visual.
- Análisis de costes y dashboards interactivos.

## 📁 Estructura del proyecto

```text
freebie-manager/
├── data/
notebooks/
├── 01_inventory_exploration.ipynb
└── 02_inventory_cleaning.ipynb
├── .gitignore
└── README.md
```

La estructura se ampliará conforme avance el desarrollo.

## 🔐 Privacidad de los datos

El inventario original contiene información personal de organización y enlaces a fotografías almacenadas en Google Drive.

Por este motivo, los archivos originales de datos se mantienen fuera del repositorio público mediante `.gitignore`.

Los notebooks publicados se preparan sin incluir resultados que expongan información privada.

## 🚀 Evolución del proyecto

Freebie Manager es un proyecto de aprendizaje y desarrollo incremental.

Su finalidad es combinar una necesidad personal real con la aplicación práctica de conocimientos de programación, gestión de bases de datos y análisis de información.

El proyecto evolucionará progresivamente conforme se incorporen nuevas funcionalidades y herramientas.

---

**AMRA's Project Lab** 💜  
*Learning by building. Driven by curiosity.*
