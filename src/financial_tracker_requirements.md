# Financial Tracker — Documento de Requerimientos
**Versión:** 1.0  
**Fecha:** Abril 2026  
**Plataforma:** Desktop — Linux Ubuntu 24.04  
**IDE de desarrollo:** VS Code + Claude Code  

---

## 1. Visión General

**Financial Tracker** es una aplicación de escritorio minimalista y moderna para Linux Ubuntu 24.04, orientada al control personal de finanzas. Permite registrar ingresos, gastos, deudas futuras y recibir alertas por correo sobre pagos próximos. Toda la información se almacena localmente. El diseño prioriza claridad visual, íconos intuitivos y total configurabilidad por parte del usuario.

---

## 2. Stack Tecnológico Recomendado

| Componente | Tecnología | Justificación |
|---|---|---|
| Framework UI | **Python + GTK4 (via PyGObject)** | Nativo en Ubuntu, look & feel moderno, soporte Flatpak |
| Alternativa UI | **Electron + React** | Si se prefiere stack web; mayor flexibilidad visual |
| Base de datos local | **SQLite** (via `sqlite3` o `SQLAlchemy`) | Gratuita, sin servidor, embebida, confiable |
| Gráficas | **Matplotlib** o **Chart.js** (según stack) | Gráficos de barras, tortas y líneas |
| Notificaciones email | **smtplib** (Python nativo) | Sin dependencias externas adicionales |
| Reportes PDF | **ReportLab** o **WeasyPrint** | Generación de PDF desde Python |
| Empaquetado | **Flatpak** (para publicación en Flathub) | Distribución universal en Linux |
| Íconos | **Material Design Icons** o **Feather Icons** | Libres, modernos, SVG |

> **Nota:** Si se usa Python + GTK4, se recomienda `Adwaita` como tema base para una apariencia moderna y consistente con GNOME/Ubuntu.

---

## 3. Arquitectura General

```
financial_tracker/
├── main.py                  # Punto de entrada
├── db/
│   ├── database.py          # Conexión y configuración SQLite
│   ├── models.py            # Modelos de tablas
│   └── migrations/          # Scripts de migración de esquema
├── modules/
│   ├── dashboard/           # Módulo Home / Dashboard
│   ├── income/              # Módulo de Ingresos
│   ├── expenses/            # Módulo de Gastos
│   ├── debts/               # Módulo de Deudas futuras
│   ├── notifications/       # Módulo de notificaciones por correo
│   ├── reports/             # Módulo de Reportería
│   └── settings/            # Módulo de Configuración
├── assets/
│   ├── icons/               # Íconos SVG por categoría
│   └── styles/              # CSS / estilos globales
├── utils/
│   ├── email_sender.py      # Lógica de envío de correos
│   ├── pdf_exporter.py      # Generación de PDFs
│   └── helpers.py           # Funciones utilitarias
└── config/
    └── app_config.json      # Configuración de la aplicación
```

---

## 4. Base de Datos Local (SQLite)

### 4.1 Tablas Principales

#### `income_types` — Tipos de ingreso
| Campo | Tipo | Descripción |
|---|---|---|
| id | INTEGER PK | Identificador único |
| name | TEXT | Nombre (ej. Salario, Freelance) |
| icon | TEXT | Nombre del ícono asociado |
| is_active | BOOLEAN | Habilitado/deshabilitado |
| created_at | DATETIME | Fecha de creación |

#### `expense_categories` — Categorías de gasto
| Campo | Tipo | Descripción |
|---|---|---|
| id | INTEGER PK | Identificador único |
| name | TEXT | Nombre (ej. Servicios públicos) |
| icon | TEXT | Nombre del ícono asociado |
| color | TEXT | Color HEX para gráficas |
| is_active | BOOLEAN | Habilitado/deshabilitado |
| created_at | DATETIME | Fecha de creación |

#### `income_records` — Registros de ingresos
| Campo | Tipo | Descripción |
|---|---|---|
| id | INTEGER PK | Identificador único |
| income_type_id | INTEGER FK | Tipo de ingreso |
| amount | REAL | Monto |
| description | TEXT | Descripción opcional |
| date | DATE | Fecha del ingreso |
| payment_method_id | INTEGER FK | Método de pago |
| created_at | DATETIME | Fecha de registro |

#### `expense_records` — Registros de gastos
| Campo | Tipo | Descripción |
|---|---|---|
| id | INTEGER PK | Identificador único |
| category_id | INTEGER FK | Categoría del gasto |
| amount | REAL | Monto |
| description | TEXT | Descripción del gasto |
| date | DATE | Fecha del gasto |
| payment_method_id | INTEGER FK | Método de pago |
| is_recurring | BOOLEAN | ¿Es recurrente? |
| created_at | DATETIME | Fecha de registro |

#### `debts` — Deudas / pagos futuros
| Campo | Tipo | Descripción |
|---|---|---|
| id | INTEGER PK | Identificador único |
| name | TEXT | Nombre de la deuda/obligación |
| category_id | INTEGER FK | Categoría asociada |
| amount | REAL | Monto total |
| due_date | DATE | Fecha límite de pago |
| status_id | INTEGER FK | Estado (Pendiente, Pagado, Vencido) |
| notify_days_before | INTEGER | Días de anticipación para alerta |
| notify_email | TEXT | Correo para la notificación |
| notes | TEXT | Notas adicionales |
| created_at | DATETIME | Fecha de creación |

#### `payment_methods` — Métodos de pago
| Campo | Tipo | Descripción |
|---|---|---|
| id | INTEGER PK | Identificador único |
| name | TEXT | Nombre (ej. Efectivo, Transferencia) |
| icon | TEXT | Ícono asociado |
| is_active | BOOLEAN | Habilitado/deshabilitado |

#### `debt_statuses` — Estados de deudas
| Campo | Tipo | Descripción |
|---|---|---|
| id | INTEGER PK | Identificador único |
| name | TEXT | Nombre (ej. Pendiente, Pagado, Vencido) |
| color | TEXT | Color HEX del estado |

#### `notification_log` — Historial de notificaciones enviadas
| Campo | Tipo | Descripción |
|---|---|---|
| id | INTEGER PK | Identificador único |
| debt_id | INTEGER FK | Deuda asociada |
| sent_at | DATETIME | Fecha y hora del envío |
| email_to | TEXT | Destinatario |
| status | TEXT | Enviado / Error |
| error_message | TEXT | Mensaje de error (si aplica) |

#### `app_settings` — Configuración general de la app
| Campo | Tipo | Descripción |
|---|---|---|
| key | TEXT PK | Clave de configuración |
| value | TEXT | Valor de configuración |
| description | TEXT | Descripción del parámetro |

---

## 5. Módulos de la Aplicación

### 5.1 Módulo Home — Dashboard

**Descripción:** Pantalla principal de la aplicación. Muestra un resumen visual e interactivo de la situación financiera mensual del usuario.

**Funcionalidades:**

- Filtro por mes y año (selector de fecha en la parte superior)
- Tarjetas de resumen (KPI Cards):
  - Total de ingresos del mes
  - Total de gastos del mes
  - Balance disponible (Ingresos - Gastos)
  - Total de deudas pendientes del mes
- Gráfico de barras: Ingresos vs Gastos por semana dentro del mes seleccionado
- Gráfico de torta/dona: Distribución de gastos por categoría
- Gráfico de línea: Evolución del balance durante el mes
- Lista de últimos 5 movimientos registrados (ingresos + gastos)
- Alertas visuales de deudas próximas a vencer (próximos 7 días)
- Indicador de color en balance: verde (positivo), amarillo (< 10% del ingreso), rojo (negativo)

**Requisitos técnicos:**

- El dashboard debe recalcularse automáticamente al cambiar el filtro de mes
- Los gráficos deben ser interactivos (hover con detalle del valor)
- Tiempo de carga del dashboard: < 1 segundo

---

### 5.2 Módulo de Ingresos

**Descripción:** Registro y gestión de todas las entradas de dinero del usuario.

**Funcionalidades:**

- Formulario de registro de ingreso:
  - Tipo de ingreso (Salario, Freelance, Arriendo, Venta, Otro — configurable)
  - Monto
  - Fecha
  - Método de pago (Efectivo, Transferencia, etc.)
  - Descripción / nota (opcional)
- Listado de ingresos con filtro por:
  - Mes / año
  - Tipo de ingreso
  - Método de pago
- Acciones sobre registros: Editar, Eliminar
- Confirmación antes de eliminar
- Indicador de ícono por tipo de ingreso en la lista

**Validaciones:**
- Monto obligatorio, mayor a 0
- Fecha obligatoria (por defecto: fecha actual)
- Tipo de ingreso obligatorio

---

### 5.3 Módulo de Gastos

**Descripción:** Registro y gestión de todos los egresos del usuario, organizados por categorías configurables.

**Funcionalidades:**

- Formulario de registro de gasto:
  - Categoría (seleccionable con ícono visual)
  - Monto
  - Fecha
  - Método de pago
  - Descripción (obligatoria en esta pantalla, para mayor trazabilidad)
  - Marcar como gasto recurrente (mensual)
- Listado de gastos con filtro por:
  - Mes / año
  - Categoría
  - Método de pago
  - Tipo (único / recurrente)
- Acciones: Editar, Eliminar, Duplicar registro
- Vista de **Top 10 categorías más usadas** (por frecuencia de registro en los últimos 3 meses):
  - Mostrada como ranking visual con barra de progreso y ícono
  - Accesible desde la pantalla de gastos (panel lateral o pestaña)

**Categorías predefinidas (top 10 sugerido, modificable):**

| # | Categoría | Ícono sugerido |
|---|---|---|
| 1 | Servicios Públicos | 💡 |
| 2 | Alimentación | 🛒 |
| 3 | Transporte | 🚌 |
| 4 | Salud | 🏥 |
| 5 | Entretenimiento | 🎬 |
| 6 | Educación | 📚 |
| 7 | Arriendo / Vivienda | 🏠 |
| 8 | Ropa y Calzado | 👕 |
| 9 | Telecomunicaciones | 📱 |
| 10 | Otros pagos | 📋 |

> Las categorías son totalmente configurables: el usuario puede agregar, editar, desactivar o eliminar cualquier categoría y asignarle un ícono y color.

---

### 5.4 Módulo de Deudas Futuras

**Descripción:** Programación y seguimiento de obligaciones financieras con fecha de vencimiento.

**Funcionalidades:**

- Formulario de registro de deuda:
  - Nombre / descripción de la deuda
  - Categoría asociada
  - Monto
  - Fecha de vencimiento del pago
  - Estado inicial: Pendiente
  - Días de anticipación para notificación (ej. 3, 5, 7 días antes)
  - Correo electrónico para notificación
  - Notas adicionales
- Listado de deudas con filtro por:
  - Estado (Pendiente, Pagado, Vencido)
  - Mes de vencimiento
- Cambio manual de estado desde la lista (ej. marcar como Pagado)
- Indicadores visuales de urgencia:
  - 🔴 Vencida (fecha pasada, sin pagar)
  - 🟡 Próxima (vence en los próximos 7 días)
  - 🟢 Vigente (más de 7 días)
  - ✅ Pagada
- Al marcar una deuda como **Pagada**, preguntar si se desea registrar automáticamente como gasto en el módulo de gastos (con la categoría y monto correspondiente)
- Acciones: Editar, Eliminar, Cambiar estado

---

### 5.5 Módulo de Notificaciones por Correo

**Descripción:** Sistema automatizado de avisos por correo electrónico sobre deudas próximas a vencer.

**Funcionalidades:**

- Verificación programada (scheduler) que corre en segundo plano al abrir la app
- Envío de correo de alerta cuando una deuda está dentro del rango configurado de días de anticipación
- Cada deuda tiene configurado individualmente:
  - Correo de destino
  - Días de anticipación para notificar
- Evitar re-envío: si ya se envió notificación para esa deuda en el día actual, no volver a enviar
- Registro de cada notificación enviada en la tabla `notification_log`
- Vista del historial de notificaciones enviadas (fecha, deuda, estado de envío)

**Configuración SMTP (en módulo de Configuración):**
- Servidor SMTP (ej. smtp.gmail.com)
- Puerto
- Usuario (correo remitente)
- Contraseña de aplicación (almacenada de forma segura, encriptada localmente)
- Opción de enviar correo de prueba para validar configuración

**Formato del correo:**
- Asunto: `⚠️ Recordatorio de pago: [Nombre de deuda] vence el [Fecha]`
- Cuerpo en HTML con detalle: nombre, monto, fecha de vencimiento, días restantes
- Pie de correo: "Enviado por Financial Tracker"

---

### 5.6 Módulo de Reportería

**Descripción:** Generación de reportes financieros con filtros flexibles para análisis de ingresos y gastos.

**Reportes disponibles:**

#### R1 — Reporte Mensual de Ingresos y Gastos
- Filtro: mes y año
- Contenido: tabla de ingresos por tipo, tabla de gastos por categoría, balance del mes
- Gráfico de barras comparativo ingresos vs gastos

#### R2 — Reporte Anual Consolidado
- Filtro: año
- Contenido: resumen mes a mes de ingresos, gastos y balance
- Gráfico de línea de evolución mensual durante el año
- Mes con mayor ingreso, mes con mayor gasto

#### R3 — Reporte por Categoría de Gasto
- Filtro: categoría + rango de fechas (mes inicio — mes fin)
- Contenido: todos los registros de esa categoría en el período
- Total gastado, promedio mensual, número de transacciones

#### R4 — Reporte de Deudas
- Filtro: estado + rango de meses
- Contenido: listado de deudas con su estado, monto y fecha de vencimiento
- Totales por estado (pendiente, pagado, vencido)

#### R5 — Reporte de Balance Acumulado
- Filtro: rango de meses (hasta 12 meses)
- Contenido: tabla acumulada mes a mes + saldo inicial configurable

**Funcionalidades generales de reportes:**
- Vista previa en pantalla antes de exportar
- Exportar a **PDF** (con encabezado y pie de página)
- Exportar a **CSV** para análisis en hojas de cálculo
- Botón de impresión directa

---

### 5.7 Módulo de Configuración

**Descripción:** Centro de control total de la aplicación. El usuario puede personalizar todos los elementos maestros y parámetros del sistema.

#### 5.7.1 Gestión de Categorías de Gasto
- Listar, agregar, editar, activar/desactivar categorías
- Asignar ícono (selector visual de íconos disponibles)
- Asignar color (selector de color HEX)
- No se puede eliminar una categoría que tenga registros asociados; solo desactivar

#### 5.7.2 Gestión de Tipos de Ingreso
- Listar, agregar, editar, activar/desactivar tipos de ingreso
- Asignar ícono

#### 5.7.3 Gestión de Métodos de Pago
- Listar, agregar, editar, activar/desactivar métodos de pago
- Ejemplos: Efectivo, Tarjeta débito, Tarjeta crédito, Transferencia, Nequi/Daviplata

#### 5.7.4 Gestión de Estados de Deuda
- Visualizar estados del sistema (Pendiente, Pagado, Vencido)
- Editar nombre y color de cada estado
- No se permite eliminar estados base del sistema

#### 5.7.5 Configuración de Correo (SMTP)
- Campos: servidor, puerto, usuario, contraseña de app, TLS/SSL
- Botón: "Enviar correo de prueba"
- Contraseña almacenada con encriptación local (ej. `cryptography` / Fernet)

#### 5.7.6 Configuración General
- Nombre del usuario (aparece en reportes y correos)
- Moneda local (COP, USD, EUR — con símbolo configurable)
- Formato de fecha preferido (dd/mm/yyyy o mm/dd/yyyy)
- Saldo inicial de referencia (para cálculos de balance acumulado)
- Tema visual: Claro / Oscuro

#### 5.7.7 Respaldo y Restauración de Datos
- Exportar toda la base de datos (archivo `.db` o `.json`)
- Importar/restaurar desde respaldo
- Historial de últimos 5 respaldos con fecha y tamaño

---

## 6. Funcionalidades Adicionales Recomendadas

Estas funcionalidades no fueron mencionadas explícitamente pero agregan valor real al producto:

### 6.1 Gastos Recurrentes Automáticos
- Si un gasto está marcado como recurrente, la app pregunta al inicio de cada mes si se desea registrar automáticamente
- Evita el olvido de registrar pagos fijos (arriendo, servicios, suscripciones)

### 6.2 Presupuestos por Categoría (Budget Goals)
- El usuario puede definir un presupuesto mensual máximo por categoría
- El dashboard muestra el % de ejecución del presupuesto con indicador de color
- Alerta visual cuando se supera el 80% del presupuesto de una categoría

### 6.3 Búsqueda Global
- Barra de búsqueda en la parte superior de la app
- Permite buscar por descripción en ingresos, gastos y deudas
- Resultados agrupados por tipo con enlace directo al registro

### 6.4 Historial de Auditoría (Changelog)
- Registro interno de cambios: quién (usuario de la sesión) modificó qué registro y cuándo
- Útil para rastrear correcciones o eliminaciones accidentales
- Solo visible en configuración > historial de cambios

### 6.5 Modo Oscuro / Claro
- Toggle rápido en la barra superior
- Persiste entre sesiones
- Paleta de colores coherente con Material Design o Adwaita

### 6.6 Atajos de Teclado
| Acción | Atajo |
|---|---|
| Nuevo ingreso | `Ctrl + I` |
| Nuevo gasto | `Ctrl + E` |
| Nueva deuda | `Ctrl + D` |
| Ir al Dashboard | `Ctrl + H` |
| Buscar | `Ctrl + F` |
| Exportar reporte | `Ctrl + P` |

---

## 7. Flujo de Navegación

```
BARRA LATERAL (siempre visible)
├── 🏠 Dashboard (Home)
├── 💰 Ingresos
├── 💸 Gastos
├── 🗓️ Deudas Futuras
├── 📊 Reportes
└── ⚙️ Configuración
    ├── Categorías de Gasto
    ├── Tipos de Ingreso
    ├── Métodos de Pago
    ├── Estados de Deuda
    ├── Presupuestos
    ├── Correo (SMTP)
    ├── General
    └── Respaldo de Datos
```

---

## 8. Diseño Visual — Lineamientos

- **Estilo:** Minimalista, moderno, limpio
- **Tipografía:** Inter o Roboto (Google Fonts, open source)
- **Paleta base sugerida:**
  - Fondo claro: `#F8F9FA` / `#FFFFFF`
  - Fondo oscuro: `#1E1E2E` / `#2A2A3C`
  - Acento primario: `#4F8EF7` (azul)
  - Éxito / positivo: `#2ECC71` (verde)
  - Alerta / advertencia: `#F39C12` (amarillo)
  - Error / negativo: `#E74C3C` (rojo)
- **Íconos:** Un ícono distinto y representativo por cada categoría de gasto/ingreso (SVG, tamaño mínimo 24px)
- **Tarjetas KPI:** Bordes redondeados, sombra suave, ícono grande a la izquierda
- **Tablas de datos:** Filas alternadas en color, hover highlight, columna de acciones alineada a la derecha
- **Sin scroll horizontal en ninguna pantalla**
- **Responsive al tamaño de la ventana** (mínimo recomendado: 1024x768)

---

## 9. Requisitos No Funcionales

| Categoría | Requisito |
|---|---|
| Rendimiento | Inicio de la aplicación < 3 segundos |
| Rendimiento | Carga de cualquier módulo < 1 segundo |
| Seguridad | Contraseña SMTP encriptada (no en texto plano) |
| Integridad | No se pueden eliminar registros maestros con dependencias activas |
| Portabilidad | Empaquetable como Flatpak para distribución en Flathub |
| Compatibilidad | Linux Ubuntu 24.04 LTS (arquitectura x86_64) |
| Almacenamiento | Base de datos SQLite en directorio `~/.local/share/financial-tracker/` |
| Respaldo | Exportación de BD en cualquier momento desde configuración |
| Mantenibilidad | Código modular por funcionalidad (una carpeta por módulo) |
| Usabilidad | La app debe ser completamente operable sin conexión a internet (excepto envío de correos) |

---

## 10. Datos Iniciales (Seed Data)

Al instalar la aplicación por primera vez, se cargarán automáticamente:

**Categorías de gasto (10 predefinidas, todas activas):**
Servicios Públicos, Alimentación, Transporte, Salud, Entretenimiento, Educación, Arriendo/Vivienda, Ropa y Calzado, Telecomunicaciones, Otros.

**Tipos de ingreso (4 predefinidos):**
Salario, Freelance / Honorarios, Arriendo recibido, Otros ingresos.

**Métodos de pago (5 predefinidos):**
Efectivo, Tarjeta Débito, Tarjeta Crédito, Transferencia Bancaria, Billetera Digital.

**Estados de deuda (3, no eliminables):**
Pendiente (🟡), Pagado (✅), Vencido (🔴).

**Configuración general por defecto:**
- Moneda: COP ($ colombiano)
- Formato de fecha: dd/mm/yyyy
- Tema: Claro
- Días anticipación notificación: 5

---

## 11. Fases de Desarrollo Sugeridas

| Fase | Contenido | Prioridad |
|---|---|---|
| **Fase 1 — Base** | Configuración del proyecto, BD SQLite, modelos, navegación lateral, módulo de Configuración | Alta |
| **Fase 2 — Core** | Módulos de Ingresos y Gastos (CRUD completo + validaciones) | Alta |
| **Fase 3 — Dashboard** | Home con gráficas, KPIs, filtro por mes | Alta |
| **Fase 4 — Deudas** | Módulo de Deudas futuras + estados + integración con gastos | Media |
| **Fase 5 — Notificaciones** | Scheduler de correos, configuración SMTP, historial de envíos | Media |
| **Fase 6 — Reportes** | Los 5 reportes con exportación PDF y CSV | Media |
| **Fase 7 — Plus** | Presupuestos por categoría, búsqueda global, modo oscuro, atajos de teclado | Baja |
| **Fase 8 — Distribución** | Empaquetado Flatpak, metadatos para Flathub | Baja |

---

## 12. Instrucciones para Claude Code

Al usar este documento con Claude Code en VS Code, seguir este orden:

1. Compartir este documento completo como contexto inicial
2. Solicitar la creación del proyecto base: estructura de carpetas, dependencias y configuración de la BD
3. Desarrollar módulo por módulo siguiendo las fases definidas en la sección 11
4. Para cada módulo, pedir primero los modelos/BD, luego la lógica de negocio y por último la interfaz
5. Solicitar pruebas unitarias básicas para la capa de datos y lógica de negocio
6. Al finalizar cada fase, solicitar una revisión de integración antes de pasar a la siguiente

---

*Documento generado para el proyecto Financial Tracker — Yovani | Bogotá, Colombia*
