# Financial Tracker v1.2.2

Aplicación de escritorio minimalista y moderna para Linux Ubuntu 24.04. Control personal de finanzas: ingresos, gastos, deudas futuras, alertas por correo, reportes exportables y auditoría completa de cambios.

---

## Características principales

### Dashboard
- Tarjetas KPI: ingresos, gastos, balance y deudas pendientes del mes
- Indicador de color en balance: verde (positivo), amarillo (< 10% del ingreso), rojo (negativo)
- Gráfico de barras: ingresos vs gastos por semana
- Gráfico de torta/dona: distribución de gastos por categoría
- Gráfico de línea: evolución del balance durante el mes
- Alertas visuales de deudas próximas a vencer (próximos 7 días)
- Últimos 5 movimientos registrados
- Filtro por mes y año

### Ingresos
- Registro con tipo de ingreso, monto, fecha, método de pago y descripción
- Filtros por mes/año, tipo de ingreso y método de pago
- Editar y eliminar con confirmación
- Total del período en tiempo real

### Gastos
- Registro con categoría (color), monto, fecha, método de pago y descripción
- Marcar como **gasto recurrente** con indicador visual de ícono de repetición
- Acciones: editar, eliminar, duplicar registro
- Filtros por mes/año, categoría, método de pago y recurrentes
- Panel lateral **Top 10 categorías** más usadas (últimos 3 meses) con barra de progreso

### Deudas Futuras
- Registro con nombre, categoría, monto, fecha de vencimiento, días de anticipación, correo y notas
- Indicadores de urgencia: 🔴 Vencida · 🟡 Próxima · 🟢 Vigente · ✅ Pagada
- Cambio de estado directamente desde la lista mediante menú desplegable
- Al marcar como **Pagada**: opción de registrar automáticamente como gasto

### Reportes
| Reporte | Descripción |
|---|---|
| R1 — Mensual | Ingresos y gastos del mes con resumen |
| R2 — Anual | Consolidado mes a mes con totales |
| R3 — Por Categoría | Todos los gastos de una categoría en un rango de fechas |
| R4 — Deudas | Listado de deudas por estado y período |
| R5 — Balance Acumulado | Evolución mes a mes con acumulado |
| R6 — Auditoría | Registro de todos los cambios realizados, filtrable por mes, tabla y acción |

- Vista previa en pantalla antes de exportar
- Exportar a **PDF** (encabezado, pie de página, columnas con ajuste automático de texto, repetición de encabezado en cada página)
- Exportar a **CSV**
- Paginación en vista previa del reporte R6 (50 registros por página)

### Auditoría de transacciones
- Cada **INSERT, UPDATE y DELETE** sobre ingresos, gastos y estado de deudas queda registrado
- Granularidad por campo: un registro de auditoría por cada campo modificado en un UPDATE
- Campos auditados: tabla, ID del registro, acción, campo, valor anterior, valor nuevo, usuario y fecha/hora
- Configuraciones auditadas: nombre de usuario, moneda, símbolo, saldo inicial, formato de fecha y tema
- La tabla `audit_log` se migra automáticamente en bases de datos existentes (sin pérdida de datos)
- Consulta disponible como **R6 — Auditoría** en la sección Reportes
- PDF con filas coloreadas por acción (verde INSERT · amarillo UPDATE · rojo DELETE) y leyenda

### Configuración
- **Categorías de gasto**: agregar, editar, asignar color, activar/desactivar
- **Tipos de ingreso**: gestión completa
- **Métodos de pago**: gestión completa
- **Estados de deuda**: editar nombre y color (los 3 base no se eliminan)
- **Presupuestos**: presupuesto mensual máximo por categoría con indicador de ejecución (🟢/🟡/🔴)
- **Correo SMTP**: configuración con contraseña almacenada de forma segura (keyring)
- **General**: nombre de usuario, moneda (COP/USD/EUR), formato de fecha, saldo inicial, tema
- **Respaldo**: exportar/restaurar base de datos, historial de últimos 5 respaldos
- **Historial de notificaciones**: log de correos enviados

### Notificaciones por correo
- Verificación automática al abrir la app y cada 12 horas
- Alerta individual por deuda según sus días de anticipación configurados
- Sin reenvío duplicado el mismo día
- Correo HTML con detalle: nombre, monto, fecha de vencimiento, días restantes
- Correo de prueba desde la configuración

### Ayuda
- Panel con lista de **atajos de teclado** con estilo de pastilla monoespaciada
- Botón **Acerca de** que abre un diálogo centrado con ícono, versión, autor, correo y enlace al repositorio

### Funcionalidades adicionales
- **Ícono de aplicación**: ícono propio integrado en el sistema (XDG) y visible en el taskbar
- **Modo oscuro/claro**: toggle en la barra superior (persiste entre sesiones)
- **Búsqueda global**: `Ctrl+F` — busca en la vista activa
- **Gastos recurrentes**: al inicio de cada mes pregunta si registrar automáticamente
- **Atajos de teclado**: `Ctrl+I` (ingreso), `Ctrl+E` (gasto), `Ctrl+D` (deuda), `Ctrl+H` (dashboard), `Ctrl+P` (reportes)
- **Botón Salir** en la parte inferior del sidebar para cerrar la aplicación

---

## Stack tecnológico

| Componente | Tecnología |
|---|---|
| UI Framework | Python + GTK4 + Libadwaita |
| Base de datos | SQLite (`~/.local/share/financial-tracker/`) |
| Gráficos | Matplotlib (backend GTK4Agg) |
| Exportación PDF | ReportLab |
| Íconos | SVG + cairosvg (PNG en tamaños XDG estándar) |
| Contraseñas | keyring (almacenamiento seguro del sistema) |
| Notificaciones | smtplib (Python nativo) |

---

## Requisitos del sistema

- Linux Ubuntu 24.04 LTS (x86_64)
- Python 3.10+
- GTK4 + Libadwaita

---

## Instalación

### 1. Dependencias del sistema

```bash
sudo apt install libgtk-4-dev libadwaita-1-dev python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1
```

### 2. Entorno virtual y dependencias Python

```bash
python3 -m venv --system-site-packages venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Ejecutar

```bash
python src/main.py
```

---

## Estructura del proyecto

```
financial-tracker/
├── src/
│   ├── main.py                        # Punto de entrada, shell + sidebar
│   ├── db/
│   │   └── database.py                # Tablas SQLite, CRUD, auditoría
│   ├── modules/
│   │   ├── dashboard/view.py          # KPIs + 3 gráficos
│   │   ├── income/view.py             # Módulo ingresos
│   │   ├── expenses/view.py           # Módulo gastos + Top 10
│   │   ├── debts/view.py              # Módulo deudas futuras
│   │   ├── notifications/notifier.py  # Scheduler de correos
│   │   ├── reports/view.py            # 6 reportes + PDF/CSV + paginación
│   │   ├── help/view.py               # Atajos de teclado + diálogo Acerca de
│   │   └── settings/view.py           # Configuración completa
│   ├── assets/
│   │   ├── styles/app.css             # Estilos GTK
│   │   └── icons/                     # Ícono de la app (SVG + PNG)
│   └── utils/
│       ├── helpers.py                 # Formateo moneda/fecha
│       ├── email_sender.py            # HTML email templates
│       └── pdf_exporter.py            # Generación PDF (ReportLab)
├── requirements.txt
└── README.md
```

---

## Base de datos

La base de datos se almacena en `~/.local/share/financial-tracker/financial_tracker.db` y se inicializa automáticamente con datos por defecto:

- **10 categorías de gasto** predefinidas (modificables)
- **4 tipos de ingreso**: Salario, Freelance/Honorarios, Arriendo recibido, Otros
- **5 métodos de pago**: Efectivo, Tarjeta Débito, Tarjeta Crédito, Transferencia, Billetera Digital
- **3 estados de deuda**: Pendiente 🟡, Pagado ✅, Vencido 🔴
- Moneda por defecto: **COP** (peso colombiano)
- Formato de fecha: **dd/mm/yyyy**

### Tabla audit_log

Registra todos los cambios con los siguientes campos:

| Campo | Descripción |
|---|---|
| `table_name` | Tabla afectada (`income_records`, `expense_records`, `debts`, `app_settings`) |
| `record_id` | ID del registro modificado |
| `action` | Tipo de operación: `INSERT`, `UPDATE` o `DELETE` |
| `field_name` | Campo específico que cambió |
| `old_value` | Valor anterior al cambio |
| `new_value` | Valor nuevo |
| `user_name` | Usuario que realizó el cambio |
| `changed_at` | Fecha y hora del cambio |

---

## Historial de versiones

### v1.2.2 — Abril 2026
- **Módulo Ayuda**: nueva sección en el sidebar con tabla de atajos de teclado y diálogo "Acerca de" centrado (ícono, versión, autor, correo, enlace al repositorio)
- **Botón Salir**: agregado en la parte inferior del sidebar para cerrar la aplicación
- **Íconos del sidebar corregidos**: reemplazados íconos inexistentes por nombres válidos del tema GTK/Adwaita (`go-home-symbolic`, `list-add-symbolic`, `tag-symbolic`, `alarm-symbolic`, `x-office-spreadsheet-symbolic`, `help-browser-symbolic`, `preferences-system-symbolic`)
- **Gráficas del Dashboard modernizadas**:
  - Barras: etiquetas de valor sobre cada barra, rejilla horizontal sutil, leyenda limpia
  - Dona: eje separado para leyenda personalizada con cuadros de color, total formateado en el centro
  - Línea: suavizado por regresión polinomial (numpy), marcadores de dispersión, anotación del último valor, relleno con gradiente de transparencia

### v1.2.1 — Abril 2026
- Corrección SMTP: soporte para puerto 465 (SSL directo) además de 587 (STARTTLS) — Gmail requiere puerto 465 con `SMTP_SSL`
- Conexión SMTP manejada con context manager para cierre seguro en caso de error

### v1.2.0 — Abril 2026
- **Auditoría de transacciones**: registro automático por campo de INSERT/UPDATE/DELETE en ingresos, gastos, estado de deudas y configuraciones
- **R6 — Auditoría**: nuevo reporte con filtros por mes, tabla y acción; exportación PDF (coloreada por tipo de operación) y CSV
- **Paginación en reportes**: vista previa del R6 con navegación Anterior/Siguiente (50 registros/página)
- **Migración automática de schema**: la tabla `audit_log` se actualiza sin pérdida de datos en instalaciones existentes
- Corrección: panel de reportes cortado — `hexpand=False` en panel izquierdo + anchos mínimos por columna en vista previa
- Corrección: textos truncados en tabla de vista previa — elipsis con tooltip en columna Descripción
- Corrección: campo "Gasto recurrente" rediseñado como `CheckButton` con ícono y descripción
- Corrección: crash en módulo Presupuestos al editar valores — `GLib.idle_add` para diferir el rebuild del listbox

### v1.1.0 — Abril 2026
- Ícono de aplicación propio (SVG vectorial, generado con cairosvg en tamaños 16–512 px)
- Integración del ícono en el sistema XDG y archivo `.desktop` para el lanzador
- Corrección: `Gtk.Menu` removido en GTK4 — reemplazado por `Gtk.Popover` en módulo Deudas
- Corrección: `Gtk.Window.set_default_icon()` removido en GTK4 — reemplazado por `set_icon_name()`
- Corrección: diálogos de Gastos no se cerraban al guardar/eliminar — aplicado `GLib.idle_add(dialog.destroy)`
- Corrección: `KeyError: 'category_id'` en Configuración/Presupuestos — campo faltante añadido al query SQL
- Corrección PDF: textos superpuestos en tablas — celdas migradas a `Paragraph` con word wrap automático
- Corrección PDF: anchos de columna ajustados al ancho real de página (17 cm) en todos los reportes
- `cairosvg` añadido a `requirements.txt`

### v1.0.0 — Abril 2026
- Versión inicial con todos los módulos: Dashboard, Ingresos, Gastos, Deudas, Reportes, Configuración
- Exportación PDF y CSV
- Notificaciones por correo SMTP con deduplicación diaria
- Atajos de teclado globales
- Modo oscuro/claro persistente
- Gastos recurrentes automáticos

---

Desarrollado para Linux Ubuntu 24.04 · Python + GTK4 + Libadwaita
