#!/usr/bin/env python3
"""Módulo de Reportes — 5 tipos con vista previa, exportar PDF y CSV."""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw

import os
from datetime import datetime
from gi.repository import Pango
from utils.helpers import format_currency, month_name, MONTHS_ES

# Ancho mínimo (px) por nombre de campo — ajusta la columna al contenido esperado
_COL_WIDTHS = {
    'date':          90,
    'type_name':    110,
    'category_name':120,
    'description':  220,
    'method_name':  160,
    'amount':        95,
    'name':         150,
    'due_date':      90,
    'status_name':  100,
    'month_name':   100,
    'income':        95,
    'expense':       95,
    'balance':       95,
    'period':       120,
    'accumulated':   95,
    # Auditoría
    'changed_at':   145,
    'table_name':   120,
    'record_id':     55,
    'action':        70,
    'field_name':   110,
    'user_name':    110,
    'old_value':    160,
    'new_value':    160,
}

REPORT_TYPES = [
    ('monthly',   'R1 — Reporte Mensual'),
    ('annual',    'R2 — Reporte Anual'),
    ('category',  'R3 — Por Categoría'),
    ('debts',     'R4 — Deudas'),
    ('balance',   'R5 — Balance Acumulado'),
    ('audit',     'R6 — Auditoría'),
]

AUDIT_PAGE_SIZE = 50  # Registros por página en la vista previa


class ReportsView(Gtk.Box):
    def __init__(self, db, toast_cb, parent_win):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self.db         = db
        self.toast_cb   = toast_cb
        self.parent_win = parent_win
        self._current_type  = 'monthly'
        self._report_data   = None
        self._audit_page    = 0
        self._audit_total   = 0

        self._build_left_panel()
        self._build_right_panel()
        self._show_params('monthly')

    def refresh(self):
        pass  # Los reportes se generan a demanda

    # ------------------------------------------------------------------
    # PANEL IZQUIERDO — Tipo + Parámetros
    # ------------------------------------------------------------------
    def _build_left_panel(self):
        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        left.set_size_request(280, -1)
        left.set_hexpand(False)   # Nunca cede espacio al panel derecho
        self.append(left)
        self.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))

        # Selector de tipo
        type_label = Gtk.Label(label='Tipo de reporte', xalign=0)
        type_label.add_css_class('section-title')
        type_label.set_margin_top(16)
        type_label.set_margin_start(16)
        type_label.set_margin_bottom(8)
        left.append(type_label)

        self._type_list = Gtk.ListBox()
        self._type_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._type_list.add_css_class('boxed-list')
        self._type_list.set_margin_start(8)
        self._type_list.set_margin_end(8)
        self._type_list.connect('row-selected', self._on_type_selected)
        left.append(self._type_list)

        for key, label in REPORT_TYPES:
            row = Gtk.ListBoxRow()
            row.set_name(key)
            lbl = Gtk.Label(label=label, xalign=0)
            lbl.set_margin_top(10)
            lbl.set_margin_bottom(10)
            lbl.set_margin_start(12)
            row.set_child(lbl)
            self._type_list.append(row)

        sep = Gtk.Separator()
        sep.set_margin_top(12)
        sep.set_margin_bottom(12)
        left.append(sep)

        # Contenedor de parámetros — debe crearse ANTES de select_row
        self._params_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self._params_box.set_margin_start(12)
        self._params_box.set_margin_end(12)
        left.append(self._params_box)

        self._type_list.select_row(self._type_list.get_row_at_index(0))

        spacer = Gtk.Box()
        spacer.set_vexpand(True)
        left.append(spacer)

        # Botones de acción
        btn_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        btn_box.set_margin_start(12)
        btn_box.set_margin_end(12)
        btn_box.set_margin_bottom(16)
        left.append(btn_box)

        gen_btn = Gtk.Button(label='Generar Vista Previa')
        gen_btn.add_css_class('suggested-action')
        gen_btn.connect('clicked', self._on_generate)
        btn_box.append(gen_btn)

        pdf_btn = Gtk.Button(label='Exportar PDF')
        pdf_btn.connect('clicked', self._on_export_pdf)
        btn_box.append(pdf_btn)

        csv_btn = Gtk.Button(label='Exportar CSV')
        csv_btn.connect('clicked', self._on_export_csv)
        btn_box.append(csv_btn)

    def _on_type_selected(self, listbox, row):
        if row is None or not hasattr(self, '_preview_box'):
            return
        self._current_type = row.get_name()
        self._show_params(self._current_type)
        self._report_data = None
        self._clear_preview()

    # ------------------------------------------------------------------
    # PARÁMETROS DINÁMICOS
    # ------------------------------------------------------------------
    def _show_params(self, report_type):
        child = self._params_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._params_box.remove(child)
            child = nxt

        now = datetime.now()

        if report_type == 'monthly':
            self._p_month = self._combo_months(now.month)
            self._p_year  = self._spin_year(now.year)
            self._params_box.append(self._labeled('Mes', self._p_month))
            self._params_box.append(self._labeled('Año', self._p_year))

        elif report_type == 'annual':
            self._p_year = self._spin_year(now.year)
            self._params_box.append(self._labeled('Año', self._p_year))

        elif report_type == 'category':
            self._p_cat = Gtk.ComboBoxText()
            for c in self.db.get_expense_categories(active_only=False):
                self._p_cat.append(str(c['id']), c['name'])
            if self.db.get_expense_categories(active_only=False):
                self._p_cat.set_active(0)
            self._params_box.append(self._labeled('Categoría', self._p_cat))
            self._p_start_month = self._combo_months(1)
            self._p_start_year  = self._spin_year(now.year)
            self._p_end_month   = self._combo_months(now.month)
            self._p_end_year    = self._spin_year(now.year)
            self._params_box.append(self._labeled('Desde mes', self._p_start_month))
            self._params_box.append(self._labeled('Desde año', self._p_start_year))
            self._params_box.append(self._labeled('Hasta mes', self._p_end_month))
            self._params_box.append(self._labeled('Hasta año', self._p_end_year))

        elif report_type == 'debts':
            self._p_status = Gtk.ComboBoxText()
            self._p_status.append('0', 'Todos los estados')
            for s in self.db.get_debt_statuses():
                self._p_status.append(str(s['id']), s['name'])
            self._p_status.set_active_id('0')
            self._params_box.append(self._labeled('Estado', self._p_status))
            self._p_start_month = self._combo_months(1)
            self._p_start_year  = self._spin_year(now.year)
            self._p_end_month   = self._combo_months(now.month)
            self._p_end_year    = self._spin_year(now.year)
            self._params_box.append(self._labeled('Desde mes', self._p_start_month))
            self._params_box.append(self._labeled('Desde año', self._p_start_year))
            self._params_box.append(self._labeled('Hasta mes', self._p_end_month))
            self._params_box.append(self._labeled('Hasta año', self._p_end_year))

        elif report_type == 'balance':
            self._p_start_month = self._combo_months(1)
            self._p_start_year  = self._spin_year(now.year)
            adj = Gtk.Adjustment(value=6, lower=1, upper=24, step_increment=1)
            self._p_num_months = Gtk.SpinButton(adjustment=adj, climb_rate=1, digits=0)
            self._params_box.append(self._labeled('Mes inicio', self._p_start_month))
            self._params_box.append(self._labeled('Año inicio', self._p_start_year))
            self._params_box.append(self._labeled('Nº de meses', self._p_num_months))

        elif report_type == 'audit':
            self._p_month = self._combo_months(now.month)
            self._p_year  = self._spin_year(now.year)
            self._params_box.append(self._labeled('Mes', self._p_month))
            self._params_box.append(self._labeled('Año', self._p_year))

            self._p_audit_table = Gtk.ComboBoxText()
            self._p_audit_table.append('', 'Todas las tablas')
            for key, label in self.db._AUDIT_TABLES.items():
                self._p_audit_table.append(key, label)
            self._p_audit_table.set_active_id('')
            self._params_box.append(self._labeled('Tabla', self._p_audit_table))

            self._p_audit_action = Gtk.ComboBoxText()
            self._p_audit_action.append('', 'Todas las acciones')
            for act in ('INSERT', 'UPDATE', 'DELETE'):
                self._p_audit_action.append(act, act)
            self._p_audit_action.set_active_id('')
            self._params_box.append(self._labeled('Acción', self._p_audit_action))

    def _combo_months(self, active_month):
        combo = Gtk.ComboBoxText()
        months = ['Enero','Febrero','Marzo','Abril','Mayo','Junio',
                  'Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre']
        for i, m in enumerate(months, 1):
            combo.append(str(i), m)
        combo.set_active_id(str(active_month))
        return combo

    def _spin_year(self, value):
        adj = Gtk.Adjustment(value=value, lower=2000, upper=2100, step_increment=1)
        spin = Gtk.SpinButton(adjustment=adj, climb_rate=1, digits=0)
        spin.set_numeric(True)
        return spin

    def _labeled(self, label, widget):
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        lbl = Gtk.Label(label=label, xalign=0)
        lbl.set_size_request(100, -1)
        widget.set_hexpand(True)
        box.append(lbl)
        box.append(widget)
        return box

    # ------------------------------------------------------------------
    # PANEL DERECHO — Vista previa
    # ------------------------------------------------------------------
    def _build_right_panel(self):
        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        right.set_hexpand(True)
        self.append(right)

        preview_title = Gtk.Label(label='Vista Previa del Reporte', xalign=0)
        preview_title.add_css_class('section-title')
        preview_title.set_margin_top(16)
        preview_title.set_margin_start(16)
        preview_title.set_margin_bottom(8)
        right.append(preview_title)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.set_hexpand(True)
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        right.append(scrolled)

        self._preview_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self._preview_box.set_margin_top(8)
        self._preview_box.set_margin_bottom(16)
        self._preview_box.set_margin_start(12)
        self._preview_box.set_margin_end(12)
        self._preview_box.set_hexpand(True)
        scrolled.set_child(self._preview_box)

        placeholder = Gtk.Label(label='Selecciona parámetros y presiona "Generar Vista Previa"')
        placeholder.add_css_class('dim-label')
        placeholder.set_vexpand(True)
        placeholder.set_valign(Gtk.Align.CENTER)
        self._preview_box.append(placeholder)

    def _clear_preview(self):
        child = self._preview_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._preview_box.remove(child)
            child = nxt

    # ------------------------------------------------------------------
    # GENERAR REPORTE
    # ------------------------------------------------------------------
    def _on_generate(self, btn):
        self._clear_preview()
        currency = self.db.get_setting('currency') or 'COP'
        symbol   = self.db.get_setting('currency_symbol') or '$'

        def fmt(v):
            return format_currency(v, symbol, currency)

        rt = self._current_type

        try:
            if rt == 'monthly':
                year  = self._p_year.get_value_as_int()
                month = int(self._p_month.get_active_id())
                data  = self.db.get_monthly_report(year, month)
                self._report_data = {'type': rt, 'data': data, 'year': year, 'month': month}
                self._preview_monthly(data, fmt, year, month)

            elif rt == 'annual':
                year = self._p_year.get_value_as_int()
                data = self.db.get_annual_report(year)
                self._report_data = {'type': rt, 'data': data, 'year': year}
                self._preview_annual(data, fmt, year)

            elif rt == 'category':
                cat_id = self._p_cat.get_active_id()
                if not cat_id:
                    self.toast_cb('Selecciona una categoría.')
                    return
                sm, sy = int(self._p_start_month.get_active_id()), self._p_start_year.get_value_as_int()
                em, ey = int(self._p_end_month.get_active_id()),   self._p_end_year.get_value_as_int()
                cats = self.db.get_expense_categories(active_only=False)
                cat_name = next((c['name'] for c in cats if str(c['id']) == cat_id), '?')
                rows = self.db.get_category_report(int(cat_id), sy, sm, ey, em)
                self._report_data = {'type': rt, 'rows': rows, 'cat_name': cat_name, 'cat_id': int(cat_id)}
                self._preview_category(rows, fmt, cat_name)

            elif rt == 'debts':
                status_id = self._p_status.get_active_id()
                sm, sy = int(self._p_start_month.get_active_id()), self._p_start_year.get_value_as_int()
                em, ey = int(self._p_end_month.get_active_id()),   self._p_end_year.get_value_as_int()
                rows = self.db.get_debt_report(
                    status_id=int(status_id) if status_id != '0' else None,
                    start_year=sy, start_month=sm, end_year=ey, end_month=em
                )
                self._report_data = {'type': rt, 'rows': rows}
                self._preview_debts(rows, fmt)

            elif rt == 'balance':
                sm  = int(self._p_start_month.get_active_id())
                sy  = self._p_start_year.get_value_as_int()
                num = int(self._p_num_months.get_value())
                rows = self.db.get_balance_report(sy, sm, num)
                self._report_data = {'type': rt, 'rows': rows}
                self._preview_balance(rows, fmt)

            elif rt == 'audit':
                year   = self._p_year.get_value_as_int()
                month  = int(self._p_month.get_active_id())
                table  = self._p_audit_table.get_active_id() or None
                action = self._p_audit_action.get_active_id() or None
                self._audit_page = 0
                rows, total = self.db.get_audit_report(
                    year=year, month=month, table_filter=table,
                    action_filter=action, limit=AUDIT_PAGE_SIZE, offset=0
                )
                self._audit_total = total
                self._report_data = {
                    'type': rt, 'rows': rows, 'year': year, 'month': month,
                    'table_filter': table, 'action_filter': action,
                }
                self._preview_audit(rows, total, page=0)

        except Exception as e:
            lbl = Gtk.Label(label=f'Error generando reporte: {e}')
            lbl.add_css_class('error')
            self._preview_box.append(lbl)

    # ------------------------------------------------------------------
    # VISTAS PREVIAS
    # ------------------------------------------------------------------
    def _preview_monthly(self, data, fmt, year, month):
        s = data['summary']
        title = Gtk.Label(label=f'Reporte Mensual — {MONTHS_ES[month]} {year}', xalign=0)
        title.add_css_class('section-title')
        self._preview_box.append(title)

        kpi = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        for lbl, val, css in [
            ('Ingresos', fmt(s['income']),  'amount-income'),
            ('Gastos',   fmt(s['expense']), 'amount-expense'),
            ('Balance',  fmt(s['balance']), 'kpi-positive' if s['balance'] >= 0 else 'kpi-negative'),
        ]:
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            box.append(Gtk.Label(label=lbl))
            val_lbl = Gtk.Label(label=val)
            val_lbl.add_css_class(css)
            box.append(val_lbl)
            kpi.append(box)
        self._preview_box.append(kpi)
        self._preview_box.append(Gtk.Separator())

        self._preview_box.append(Gtk.Label(label='INGRESOS', xalign=0))
        self._preview_box.append(self._table_view(
            data['incomes'],
            ['date', 'type_name', 'description', 'method_name', 'amount'],
            ['Fecha', 'Tipo', 'Descripción', 'Método', 'Monto'],
            fmt_amount_col='amount', fmt_fn=fmt
        ))
        self._preview_box.append(Gtk.Label(label='GASTOS', xalign=0))
        self._preview_box.append(self._table_view(
            data['expenses'],
            ['date', 'category_name', 'description', 'method_name', 'amount'],
            ['Fecha', 'Categoría', 'Descripción', 'Método', 'Monto'],
            fmt_amount_col='amount', fmt_fn=fmt
        ))

    def _preview_annual(self, data, fmt, year):
        title = Gtk.Label(label=f'Reporte Anual — {year}', xalign=0)
        title.add_css_class('section-title')
        self._preview_box.append(title)

        rows_fmt = [
            {**r, 'month_name': MONTHS_ES[r['month']],
             'income': fmt(r['income']), 'expense': fmt(r['expense']), 'balance': fmt(r['balance'])}
            for r in data
        ]
        self._preview_box.append(self._table_view(
            rows_fmt,
            ['month_name', 'income', 'expense', 'balance'],
            ['Mes', 'Ingresos', 'Gastos', 'Balance']
        ))

    def _preview_category(self, rows, fmt, cat_name):
        title = Gtk.Label(label=f'Gastos — {cat_name}', xalign=0)
        title.add_css_class('section-title')
        self._preview_box.append(title)

        total = sum(r['amount'] for r in rows) if rows else 0
        total_lbl = Gtk.Label(label=f'Total: {fmt(total)} · {len(rows)} transacciones', xalign=0)
        total_lbl.add_css_class('amount-expense')
        self._preview_box.append(total_lbl)

        self._preview_box.append(self._table_view(
            rows,
            ['date', 'description', 'method_name', 'amount'],
            ['Fecha', 'Descripción', 'Método', 'Monto'],
            fmt_amount_col='amount', fmt_fn=fmt
        ))

    def _preview_debts(self, rows, fmt):
        title = Gtk.Label(label='Reporte de Deudas', xalign=0)
        title.add_css_class('section-title')
        self._preview_box.append(title)

        rows_fmt = [
            {**r, 'amount': fmt(r['amount'])}
            for r in rows
        ]
        self._preview_box.append(self._table_view(
            rows_fmt,
            ['name', 'category_name', 'amount', 'due_date', 'status_name'],
            ['Nombre', 'Categoría', 'Monto', 'Vencimiento', 'Estado']
        ))

    def _preview_balance(self, rows, fmt):
        title = Gtk.Label(label='Balance Acumulado', xalign=0)
        title.add_css_class('section-title')
        self._preview_box.append(title)

        cumulative = 0
        rows_fmt = []
        for r in rows:
            cumulative += r['balance']
            rows_fmt.append({
                'period':   f"{MONTHS_ES[r['month']]} {r['year']}",
                'income':   fmt(r['income']),
                'expense':  fmt(r['expense']),
                'balance':  fmt(r['balance']),
                'accumulated': fmt(cumulative),
            })
        self._preview_box.append(self._table_view(
            rows_fmt,
            ['period', 'income', 'expense', 'balance', 'accumulated'],
            ['Período', 'Ingresos', 'Gastos', 'Balance Mes', 'Acumulado']
        ))

    def _preview_audit(self, rows, total, page=0):
        self._clear_preview()
        rd = self._report_data

        title = Gtk.Label(
            label=f'Auditoría — {MONTHS_ES[rd["month"]]} {rd["year"]}', xalign=0
        )
        title.add_css_class('section-title')
        self._preview_box.append(title)

        total_pages = max(1, -(-total // AUDIT_PAGE_SIZE))  # ceil division
        info_lbl = Gtk.Label(
            label=f'{total} registro(s) · Página {page + 1} de {total_pages}',
            xalign=0
        )
        info_lbl.add_css_class('dim-label')
        self._preview_box.append(info_lbl)

        self._preview_box.append(self._table_view(
            rows,
            ['changed_at', 'table_name', 'record_id', 'action',
             'field_name', 'user_name', 'old_value', 'new_value'],
            ['Fecha/Hora', 'Tabla', 'ID', 'Acción',
             'Campo', 'Usuario', 'Valor anterior', 'Valor nuevo'],
        ))

        # Controles de paginación
        nav = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        nav.set_halign(Gtk.Align.CENTER)
        nav.set_margin_top(8)

        prev_btn = Gtk.Button(label='← Anterior')
        prev_btn.set_sensitive(page > 0)
        next_btn = Gtk.Button(label='Siguiente →')
        next_btn.set_sensitive((page + 1) < total_pages)

        def go_prev(_):
            self._audit_page -= 1
            self._load_audit_page()

        def go_next(_):
            self._audit_page += 1
            self._load_audit_page()

        prev_btn.connect('clicked', go_prev)
        next_btn.connect('clicked', go_next)
        nav.append(prev_btn)
        nav.append(next_btn)
        self._preview_box.append(nav)

    def _load_audit_page(self):
        """Carga la página actual de auditoría sin regenerar parámetros."""
        rd = self._report_data
        rows, total = self.db.get_audit_report(
            year=rd['year'], month=rd['month'],
            table_filter=rd.get('table_filter'),
            action_filter=rd.get('action_filter'),
            limit=AUDIT_PAGE_SIZE, offset=self._audit_page * AUDIT_PAGE_SIZE
        )
        rd['rows'] = rows
        self._audit_total = total
        self._preview_audit(rows, total, page=self._audit_page)

    def _table_view(self, rows, fields, headers, fmt_amount_col=None, fmt_fn=None):
        """Genera una tabla Gtk.Grid con los datos del reporte."""
        grid = Gtk.Grid()
        grid.set_column_spacing(12)
        grid.set_row_spacing(4)
        grid.set_margin_top(4)
        grid.set_margin_bottom(8)
        grid.set_hexpand(True)

        for col, (h, field) in enumerate(zip(headers, fields)):
            lbl = Gtk.Label(xalign=0)
            lbl.set_markup(f'<b>{h}</b>')
            min_w = _COL_WIDTHS.get(field, 100)
            lbl.set_size_request(min_w, -1)
            grid.attach(lbl, col, 0, 1, 1)

        sep = Gtk.Separator()
        grid.attach(sep, 0, 1, len(headers), 1)

        if not rows:
            lbl = Gtk.Label(label='Sin registros.', xalign=0)
            lbl.add_css_class('dim-label')
            grid.attach(lbl, 0, 2, len(headers), 1)
            return grid

        for row_idx, row in enumerate(rows, 2):
            for col, field in enumerate(fields):
                val = row.get(field)
                if val is None:
                    val = '—'
                elif fmt_amount_col and field == fmt_amount_col and fmt_fn:
                    try:
                        val = fmt_fn(float(val))
                    except (ValueError, TypeError):
                        val = str(val)
                else:
                    val = str(val)

                lbl = Gtk.Label(label=val, xalign=0)
                lbl.set_selectable(True)
                min_w = _COL_WIDTHS.get(field, 100)
                lbl.set_size_request(min_w, -1)
                # Columnas de texto libre: truncar con elipsis si no caben
                if field == 'description':
                    lbl.set_max_width_chars(32)
                    lbl.set_ellipsize(Pango.EllipsizeMode.END)
                    lbl.set_tooltip_text(val)
                grid.attach(lbl, col, row_idx, 1, 1)

        return grid

    # ------------------------------------------------------------------
    # EXPORTAR PDF
    # ------------------------------------------------------------------
    def _on_export_pdf(self, btn):
        if not self._report_data:
            self.toast_cb('Genera la vista previa primero.')
            return

        dialog = Gtk.FileChooserDialog(
            title='Guardar PDF',
            transient_for=self.parent_win,
            action=Gtk.FileChooserAction.SAVE
        )
        dialog.add_button('Cancelar', Gtk.ResponseType.CANCEL)
        dialog.add_button('Guardar', Gtk.ResponseType.ACCEPT)
        dialog.set_current_name('reporte.pdf')

        pdf_filter = Gtk.FileFilter()
        pdf_filter.set_name('Archivos PDF')
        pdf_filter.add_mime_type('application/pdf')
        dialog.add_filter(pdf_filter)

        dialog.connect('response', self._on_pdf_save_response)
        dialog.present()

    def _on_pdf_save_response(self, dialog, response_id):
        if response_id == Gtk.ResponseType.ACCEPT:
            filepath = dialog.get_file().get_path()
            dialog.destroy()
            self._export_pdf_to(filepath)
        else:
            dialog.destroy()

    def _export_pdf_to(self, filepath):
        from utils import pdf_exporter as pdf
        rd = self._report_data
        currency = self.db.get_setting('currency') or 'COP'
        symbol   = self.db.get_setting('currency_symbol') or '$'
        user     = self.db.get_setting('user_name') or 'Usuario'

        try:
            rt = rd['type']
            if rt == 'monthly':
                pdf.export_monthly_report(
                    filepath, rd['data'], rd['year'], rd['month'],
                    user, symbol, MONTHS_ES[rd['month']]
                )
            elif rt == 'annual':
                pdf.export_annual_report(filepath, rd['data'], rd['year'], user, symbol, MONTHS_ES)
            elif rt == 'category':
                pdf.export_category_report(filepath, rd['rows'], rd['cat_name'], user, symbol)
            elif rt == 'debts':
                pdf.export_debt_report(filepath, rd['rows'], user, symbol)
            elif rt == 'balance':
                pdf.export_balance_report(filepath, rd['rows'], user, symbol, MONTHS_ES)
            elif rt == 'audit':
                all_rows, _ = self.db.get_audit_report(
                    year=rd['year'], month=rd['month'],
                    table_filter=rd.get('table_filter'),
                    action_filter=rd.get('action_filter'),
                    limit=99999, offset=0
                )
                pdf.export_audit_report(
                    filepath, all_rows, user,
                    MONTHS_ES[rd['month']], rd['year']
                )

            self.toast_cb(f'PDF exportado: {os.path.basename(filepath)}')
        except Exception as e:
            self.toast_cb(f'Error al exportar PDF: {e}')

    # ------------------------------------------------------------------
    # EXPORTAR CSV
    # ------------------------------------------------------------------
    def _on_export_csv(self, btn):
        if not self._report_data:
            self.toast_cb('Genera la vista previa primero.')
            return

        dialog = Gtk.FileChooserDialog(
            title='Guardar CSV',
            transient_for=self.parent_win,
            action=Gtk.FileChooserAction.SAVE
        )
        dialog.add_button('Cancelar', Gtk.ResponseType.CANCEL)
        dialog.add_button('Guardar', Gtk.ResponseType.ACCEPT)
        dialog.set_current_name('reporte.csv')

        csv_filter = Gtk.FileFilter()
        csv_filter.set_name('Archivos CSV')
        csv_filter.add_mime_type('text/csv')
        dialog.add_filter(csv_filter)

        dialog.connect('response', self._on_csv_save_response)
        dialog.present()

    def _on_csv_save_response(self, dialog, response_id):
        if response_id == Gtk.ResponseType.ACCEPT:
            filepath = dialog.get_file().get_path()
            dialog.destroy()
            self._export_csv_to(filepath)
        else:
            dialog.destroy()

    def _export_csv_to(self, filepath):
        from utils.pdf_exporter import export_csv
        rd = self._report_data
        rt = rd['type']

        try:
            if rt == 'monthly':
                rows   = rd['data']['incomes'] + rd['data']['expenses']
                fields = ['date', 'type_name', 'category_name', 'description', 'method_name', 'amount']
            elif rt == 'annual':
                rows   = rd['data']
                fields = ['month', 'income', 'expense', 'balance']
            elif rt == 'category':
                rows   = rd['rows']
                fields = ['date', 'description', 'method_name', 'amount', 'is_recurring']
            elif rt == 'debts':
                rows   = rd['rows']
                fields = ['name', 'category_name', 'amount', 'due_date', 'status_name']
            elif rt == 'balance':
                rows   = rd['rows']
                fields = ['year', 'month', 'income', 'expense', 'balance']
            elif rt == 'audit':
                # Exportar TODOS los registros sin paginación
                rows, _ = self.db.get_audit_report(
                    year=rd['year'], month=rd['month'],
                    table_filter=rd.get('table_filter'),
                    action_filter=rd.get('action_filter'),
                    limit=99999, offset=0
                )
                fields = ['changed_at', 'table_name', 'record_id', 'action',
                          'field_name', 'user_name', 'old_value', 'new_value']
            else:
                rows, fields = [], []

            export_csv(filepath, rows, fields)
            self.toast_cb(f'CSV exportado: {os.path.basename(filepath)}')
        except Exception as e:
            self.toast_cb(f'Error al exportar CSV: {e}')
