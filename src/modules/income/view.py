#!/usr/bin/env python3
"""Módulo de Ingresos — listado, filtros y CRUD."""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, GLib

from datetime import datetime
from utils.helpers import format_currency, format_date_display, today_display, parse_date_input, month_name


class IncomesView(Gtk.Box):
    def __init__(self, db, toast_cb, parent_win):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.db         = db
        self.toast_cb   = toast_cb
        self.parent_win = parent_win

        now = datetime.now()
        self._year  = now.year
        self._month = now.month
        self._filter_type   = None
        self._filter_method = None
        self._search_query  = ''

        self._build_toolbar()
        self._build_list()
        self._build_summary()
        self.refresh()

    # ------------------------------------------------------------------
    # TOOLBAR
    # ------------------------------------------------------------------
    def _build_toolbar(self):
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        bar.set_margin_top(12)
        bar.set_margin_bottom(8)
        bar.set_margin_start(16)
        bar.set_margin_end(16)

        # Mes
        self._month_combo = Gtk.ComboBoxText()
        months = ['Enero','Febrero','Marzo','Abril','Mayo','Junio',
                  'Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre']
        for i, m in enumerate(months, 1):
            self._month_combo.append(str(i), m)
        self._month_combo.set_active_id(str(self._month))
        self._month_combo.connect('changed', self._on_filter)
        bar.append(self._month_combo)

        # Año
        adj = Gtk.Adjustment(value=self._year, lower=2000, upper=2100, step_increment=1)
        self._year_spin = Gtk.SpinButton(adjustment=adj, climb_rate=1, digits=0)
        self._year_spin.set_numeric(True)
        self._year_spin.connect('value-changed', self._on_filter)
        bar.append(self._year_spin)

        # Tipo de ingreso
        self._type_combo = Gtk.ComboBoxText()
        self._type_combo.append('0', 'Todos los tipos')
        for t in self.db.get_income_types():
            self._type_combo.append(str(t['id']), t['name'])
        self._type_combo.set_active_id('0')
        self._type_combo.connect('changed', self._on_filter)
        bar.append(self._type_combo)

        # Método de pago
        self._method_combo = Gtk.ComboBoxText()
        self._method_combo.append('0', 'Todos los métodos')
        for m in self.db.get_payment_methods():
            self._method_combo.append(str(m['id']), m['name'])
        self._method_combo.set_active_id('0')
        self._method_combo.connect('changed', self._on_filter)
        bar.append(self._method_combo)

        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        bar.append(spacer)

        # Botón agregar
        add_btn = Gtk.Button(label='+ Agregar Ingreso')
        add_btn.add_css_class('suggested-action')
        add_btn.connect('clicked', lambda _: self.open_add_dialog())
        bar.append(add_btn)

        self.append(bar)

    def _on_filter(self, widget=None):
        self._month = int(self._month_combo.get_active_id())
        self._year  = self._year_spin.get_value_as_int()
        type_id   = self._type_combo.get_active_id()
        method_id = self._method_combo.get_active_id()
        self._filter_type   = int(type_id)   if type_id   and type_id   != '0' else None
        self._filter_method = int(method_id) if method_id and method_id != '0' else None
        self.refresh()

    # ------------------------------------------------------------------
    # LISTA
    # ------------------------------------------------------------------
    def _build_list(self):
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.append(scrolled)

        self._listbox = Gtk.ListBox()
        self._listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self._listbox.add_css_class('boxed-list')
        self._listbox.set_margin_top(4)
        self._listbox.set_margin_bottom(4)
        self._listbox.set_margin_start(16)
        self._listbox.set_margin_end(16)
        scrolled.set_child(self._listbox)

    # ------------------------------------------------------------------
    # SUMMARY BAR
    # ------------------------------------------------------------------
    def _build_summary(self):
        self._summary_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._summary_bar.set_margin_top(8)
        self._summary_bar.set_margin_bottom(12)
        self._summary_bar.set_margin_start(16)
        self._summary_bar.set_margin_end(16)
        self._summary_bar.add_css_class('summary-bar')

        self._total_label = Gtk.Label(label='Total: $0')
        self._total_label.add_css_class('amount-income')
        self._summary_bar.append(self._total_label)

        self._count_label = Gtk.Label(label='0 registros')
        self._count_label.set_hexpand(True)
        self._count_label.set_halign(Gtk.Align.END)
        self._count_label.add_css_class('dim-label')
        self._summary_bar.append(self._count_label)

        self.append(self._summary_bar)

    # ------------------------------------------------------------------
    # REFRESH
    # ------------------------------------------------------------------
    def refresh(self):
        child = self._listbox.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._listbox.remove(child)
            child = nxt

        currency = self.db.get_setting('currency') or 'COP'
        symbol   = self.db.get_setting('currency_symbol') or '$'
        date_fmt = self.db.get_setting('date_format') or 'dd/mm/yyyy'

        records = self.db.get_incomes(
            self._year, self._month,
            income_type_id=self._filter_type,
            payment_method_id=self._filter_method
        )

        if self._search_query:
            q = self._search_query.lower()
            records = [r for r in records
                       if q in (r.get('description') or '').lower()
                       or q in (r.get('type_name') or '').lower()]

        total = sum(r['amount'] for r in records)

        if not records:
            row = Adw.ActionRow(title='Sin ingresos para este período')
            self._listbox.append(row)
        else:
            for r in records:
                self._listbox.append(self._income_row(r, symbol, currency, date_fmt))

        self._total_label.set_text(f'Total: {format_currency(total, symbol, currency)}')
        self._count_label.set_text(f'{len(records)} registro(s)')

    def _income_row(self, r, symbol, currency, date_fmt):
        row = Adw.ActionRow(
            title=r.get('description') or '(Sin descripción)',
            subtitle=f"{format_date_display(r['date'], date_fmt)} · {r.get('type_name','—')} · {r.get('method_name','—')}"
        )
        amount_lbl = Gtk.Label(label=format_currency(r['amount'], symbol, currency))
        amount_lbl.add_css_class('amount-income')
        amount_lbl.set_valign(Gtk.Align.CENTER)
        row.add_suffix(amount_lbl)

        edit_btn = Gtk.Button(icon_name='edit-symbolic')
        edit_btn.set_tooltip_text('Editar')
        edit_btn.set_valign(Gtk.Align.CENTER)
        edit_btn.add_css_class('flat')
        edit_btn.connect('clicked', lambda _: self._edit(r))
        row.add_suffix(edit_btn)

        del_btn = Gtk.Button(icon_name='user-trash-symbolic')
        del_btn.set_tooltip_text('Eliminar')
        del_btn.set_valign(Gtk.Align.CENTER)
        del_btn.add_css_class('flat')
        del_btn.add_css_class('destructive-action')
        del_btn.connect('clicked', lambda _: self._confirm_delete(r))
        row.add_suffix(del_btn)

        return row

    # ------------------------------------------------------------------
    # DIALOGS
    # ------------------------------------------------------------------
    def open_add_dialog(self):
        dlg = IncomeFormDialog(parent=self.parent_win, db=self.db)
        dlg.connect('response', self._on_form_response, None)
        dlg.present()

    def _edit(self, record):
        dlg = IncomeFormDialog(parent=self.parent_win, db=self.db, record=record)
        dlg.connect('response', self._on_form_response, record)
        dlg.present()

    def _on_form_response(self, dialog, response_id, record):
        if response_id == Gtk.ResponseType.OK:
            data = dialog.get_data()
            if not data:
                return
            if record:
                self.db.update_income(record['id'], **data)
                self.toast_cb('Ingreso actualizado.')
            else:
                self.db.add_income(**data)
                self.toast_cb('Ingreso registrado.')
            self.refresh()
        GLib.idle_add(dialog.destroy)

    def _confirm_delete(self, record):
        dialog = Adw.MessageDialog(
            transient_for=self.parent_win,
            heading='Eliminar ingreso',
            body=f'¿Eliminar "{record.get("description","(sin descripción)")}"?'
        )
        dialog.add_response('cancel', 'Cancelar')
        dialog.add_response('delete', 'Eliminar')
        dialog.set_response_appearance('delete', Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.connect('response', self._on_delete_response, record)
        dialog.present()

    def _on_delete_response(self, dialog, response_id, record):
        GLib.idle_add(dialog.destroy)
        if response_id == 'delete':
            self.db.delete_income(record['id'])
            self.toast_cb('Ingreso eliminado.')
            self.refresh()

    def apply_search(self, query):
        self._search_query = query
        self.refresh()


# ------------------------------------------------------------------
# FORMULARIO
# ------------------------------------------------------------------
class IncomeFormDialog(Gtk.Dialog):
    def __init__(self, parent, db, record=None):
        title = 'Editar Ingreso' if record else 'Nuevo Ingreso'
        super().__init__(transient_for=parent, modal=True, title=title)
        self.db     = db
        self.record = record
        self.set_default_size(480, 380)
        self.add_button('Cancelar', Gtk.ResponseType.CANCEL)
        save_btn = self.add_button('Guardar', Gtk.ResponseType.OK)
        save_btn.add_css_class('suggested-action')
        self.connect('response', lambda d, r: None)  # handled by caller

        content = self.get_content_area()
        content.set_spacing(12)
        content.set_margin_top(16)
        content.set_margin_bottom(16)
        content.set_margin_start(16)
        content.set_margin_end(16)

        date_fmt = self.db.get_setting('date_format') or 'dd/mm/yyyy'

        # Tipo de ingreso
        self._type_combo = Gtk.ComboBoxText()
        for t in self.db.get_income_types():
            self._type_combo.append(str(t['id']), t['name'])
        content.append(self._labeled('Tipo de ingreso *', self._type_combo))

        # Monto
        self._amount_entry = Gtk.Entry()
        self._amount_entry.set_placeholder_text('0')
        content.append(self._labeled('Monto *', self._amount_entry))

        # Fecha
        self._date_entry = Gtk.Entry()
        self._date_entry.set_text(today_display(date_fmt))
        self._date_entry.set_placeholder_text(date_fmt)
        content.append(self._labeled(f'Fecha * ({date_fmt})', self._date_entry))

        # Método de pago
        self._method_combo = Gtk.ComboBoxText()
        self._method_combo.append('0', '— Sin especificar —')
        for m in self.db.get_payment_methods():
            self._method_combo.append(str(m['id']), m['name'])
        self._method_combo.set_active_id('0')
        content.append(self._labeled('Método de pago', self._method_combo))

        # Descripción
        self._desc_entry = Gtk.Entry()
        self._desc_entry.set_placeholder_text('Descripción (opcional)')
        content.append(self._labeled('Descripción', self._desc_entry))

        if record:
            self._load(record, date_fmt)
        elif self._type_combo.get_model() and len(list(self._type_combo.get_model())) > 0:
            self._type_combo.set_active(0)

    def _labeled(self, label, widget):
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        lbl = Gtk.Label(label=label, xalign=0)
        lbl.set_size_request(160, -1)
        widget.set_hexpand(True)
        box.append(lbl)
        box.append(widget)
        return box

    def _load(self, r, date_fmt):
        if r.get('income_type_id'):
            self._type_combo.set_active_id(str(r['income_type_id']))
        self._amount_entry.set_text(str(r['amount']))
        from utils.helpers import format_date_display
        self._date_entry.set_text(format_date_display(r['date'], date_fmt))
        if r.get('payment_method_id'):
            self._method_combo.set_active_id(str(r['payment_method_id']))
        self._desc_entry.set_text(r.get('description') or '')

    def get_data(self):
        date_fmt   = self.db.get_setting('date_format') or 'dd/mm/yyyy'
        type_id    = self._type_combo.get_active_id()
        amount_str = self._amount_entry.get_text().strip().replace('.', '').replace(',', '.')
        date_iso   = parse_date_input(self._date_entry.get_text(), date_fmt)
        method_id  = self._method_combo.get_active_id()
        desc       = self._desc_entry.get_text().strip()

        if not type_id:
            self._error('Selecciona un tipo de ingreso.')
            return None
        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError
        except ValueError:
            self._error('El monto debe ser un número mayor a 0.')
            return None
        if not date_iso:
            self._error(f'Ingresa la fecha en formato {date_fmt}.')
            return None

        return {
            'income_type_id':    int(type_id),
            'amount':            amount,
            'description':       desc or None,
            'date_str':          date_iso,
            'payment_method_id': int(method_id) if method_id and method_id != '0' else None,
        }

    def _error(self, msg):
        dlg = Adw.MessageDialog(transient_for=self, heading='Error', body=msg)
        dlg.add_response('ok', 'OK')
        dlg.present()
