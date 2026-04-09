# Financial Tracker v1.1.0

Aplicación de escritorio minimalista y moderna para Linux Ubuntu 24.04. Control personal de finanzas: ingresos, gastos, deudas futuras, alertas por correo y reportes exportables.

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
- Marcar como gasto recurrente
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

- Vista previa en pantalla antes de exportar
- Exportar a **PDF** (encabezado, pie de página y columnas con ajuste automático de texto)
- Exportar a **CSV**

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

### Funcionalidades adicionales
- **Ícono de aplicación**: ícono propio integrado en el sistema (XDG) y visible en el taskbar
- **Modo oscuro/claro**: toggle en la barra superior (persiste entre sesiones)
- **Búsqueda global**: `Ctrl+F` — busca en la vista activa
- **Gastos recurrentes**: al inicio de cada mes pregunta si registrar automáticamente
- **Atajos de teclado**: `Ctrl+I` (ingreso), `Ctrl+E` (gasto), `Ctrl+D` (deuda), `Ctrl+H` (dashboard), `Ctrl+P` (reportes)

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
│   │   └── database.py                # 10 tablas SQLite + seed data
│   ├── modules/
│   │   ├── dashboard/view.py          # KPIs + 3 gráficos
│   │   ├── income/view.py             # Módulo ingresos
│   │   ├── expenses/view.py           # Módulo gastos + Top 10
│   │   ├── debts/view.py              # Módulo deudas futuras
│   │   ├── notifications/notifier.py  # Scheduler de correos
│   │   ├── reports/view.py            # 5 reportes + PDF/CSV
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

---

## Historial de versiones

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
