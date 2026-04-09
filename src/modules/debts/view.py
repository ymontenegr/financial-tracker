#!/usr/bin/env python3
"""Módulo de Deudas Futuras — estados, urgencia, notificaciones y CRUD."""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, GLib

from datetime import datetime
from utils.helpers import (
    format_currency, format_date_display, today_display,
    parse_date_input, days_until, urgency_label
)


class DebtsView(Gtk.Box):
    def __init__(self, db, toast_cb, parent_win, on_expense_added=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.db               = db
        self.toast_cb         = toast_cb
        self.parent_win       = parent_win
        self.on_expense_added = on_expense_added

        self._filter_status = None  # None = todos
        self._filter_year   = None
        self._filter_month  = None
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

        # Estado
        self._status_combo = Gtk.ComboBoxText()
        self._status_combo.append('0', 'Todos los estados')
        for s in self.db.get_debt_statuses():
            self._status_combo.append(str(s['id']), s['name'])
        self._status_combo.set_active_id('0')
        self._status_combo.connect('changed', self._on_filter)
        bar.append(self._status_combo)

        # Vencimiento mes/año
        lbl = Gtk.Label(label='Vence en:')
        bar.append(lbl)

        now = datetime.now()
        self._month_combo = Gtk.ComboBoxText()
        self._month_combo.append('0', 'Cualquier mes')
        months = ['Enero','Febrero','Marzo','Abril','Mayo','Junio',
                  'Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre']
        for i, m in enumerate(months, 1):
            self._month_combo.append(str(i), m)
        self._month_combo.set_active_id('0')
        self._month_combo.connect('changed', self._on_filter)
        bar.append(self._month_combo)

        adj = Gtk.Adjustment(value=now.year, lower=2000, upper=2100, step_increment=1)
        self._year_spin = Gtk.SpinButton(adjustment=adj, climb_rate=1, digits=0)
        self._year_spin.set_numeric(True)
        self._year_spin.connect('value-changed', self._on_filter)
        bar.append(self._year_spin)

        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        bar.append(spacer)

        add_btn = Gtk.Button(label='+ Nueva Deuda')
        add_btn.add_css_class('suggested-action')
        add_btn.connect('clicked', lambda _: self.open_add_dialog())
        bar.append(add_btn)

        self.append(bar)

    def _on_filter(self, widget=None):
        status_id = self._status_combo.get_active_id()
        month_id  = self._month_combo.get_active_id()
        self._filter_status = int(status_id) if status_id and status_id != '0' else None
        self._filter_month  = int(month_id)  if month_id  and month_id  != '0' else None
        self._filter_year   = self._year_spin.get_value_as_int() if self._filter_month else None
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
    # SUMMARY
    # ------------------------------------------------------------------
    def _build_summary(self):
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        bar.set_margin_top(8)
        bar.set_margin_bottom(12)
        bar.set_margin_start(16)
        bar.set_margin_end(16)
        bar.add_css_class('summary-bar')

        self._total_label = Gtk.Label(label='Total pendiente: $0')
        self._total_label.add_css_class('kpi-warning')
        bar.append(self._total_label)

        self._count_label = Gtk.Label(label='0 deudas')
        self._count_label.set_hexpand(True)
        self._count_label.set_halign(Gtk.Align.END)
        self._count_label.add_css_class('dim-label')
        bar.append(self._count_label)

        self.append(bar)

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

        records = self.db.get_debts(
            status_id=self._filter_status,
            year=self._filter_year,
            month=self._filter_month
        )

        if self._search_query:
            q = self._search_query.lower()
            records = [r for r in records
                       if q in (r.get('name') or '').lower()
                       or q in (r.get('notes') or '').lower()]

        pending_total = sum(r['amount'] for r in records if r.get('status_id') == 1)

        if not records:
            row = Adw.ActionRow(title='Sin deudas para los filtros seleccionados')
            self._listbox.append(row)
        else:
            for r in records:
                self._listbox.append(self._debt_row(r, symbol, currency, date_fmt))

        self._total_label.set_text(
            f'Total pendiente: {format_currency(pending_total, symbol, currency)}'
        )
        self._count_label.set_text(f'{len(records)} deuda(s)')

    def _debt_row(self, r, symbol, currency, date_fmt):
        days  = days_until(r['due_date'])
        emoji, _ = urgency_label(days)
        status_name = r.get('status_name', '')
        status_id   = r.get('status_id', 1)

        if status_id == 2:   # Pagado
            urgency_text = '✅ Pagado'
        elif days is not None and days < 0:
            urgency_text = f'🔴 Vencida hace {abs(days)} día(s)'
        elif days == 0:
            urgency_text = '🔴 Vence HOY'
        elif days is not None and days <= 7:
            urgency_text = f'🟡 Vence en {days} día(s)'
        else:
            urgency_text = f'🟢 Vence el {format_date_display(r["due_date"], date_fmt)}'

        amount_str = format_currency(r['amount'], symbol, currency)
        subtitle   = f"{urgency_text} · {amount_str}"
        if r.get('category_name'):
            subtitle += f" · {r['category_name']}"

        row = Adw.ActionRow(title=r['name'], subtitle=subtitle)

        # Badge de estado
        badge = Gtk.Label(label=status_name)
        badge.set_valign(Gtk.Align.CENTER)
        if status_id == 1:
            badge.add_css_class('badge-warning')
        elif status_id == 2:
            badge.add_css_class('badge-paid')
        else:
            badge.add_css_class('badge-overdue')
        row.add_suffix(badge)

        # Cambiar estado
        statuses = self.db.get_debt_statuses()
        status_btn = Gtk.MenuButton()
        status_btn.set_icon_name('view-more-symbolic')
        status_btn.set_tooltip_text('Cambiar estado')
        status_btn.set_valign(Gtk.Align.CENTER)
        status_btn.add_css_class('flat')

        popover = Gtk.Popover()
        status_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        status_box.set_margin_top(8)
        status_box.set_margin_bottom(8)
        status_box.set_margin_start(8)
        status_box.set_margin_end(8)
        for s in statuses:
            btn = Gtk.Button(label=s['name'])
            btn.add_css_class('flat')
            btn.connect('clicked', self._on_status_change, r, s['id'], s['name'], popover)
            status_box.append(btn)
        popover.set_child(status_box)
        status_btn.set_popover(popover)
        row.add_suffix(status_btn)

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
    # CAMBIO DE ESTADO
    # ------------------------------------------------------------------
    def _on_status_change(self, btn, debt, new_status_id, status_name, popover):
        popover.popdown()
        self.db.update_debt_status_id(debt['id'], new_status_id)
        self.toast_cb(f'Estado cambiado a "{status_name}".')

        if new_status_id == 2:  # Pagado
            self._ask_register_as_expense(debt)
        else:
            self.refresh()

    def _ask_register_as_expense(self, debt):
        dialog = Adw.MessageDialog(
            transient_for=self.parent_win,
            heading='Registrar como gasto',
            body=f'¿Deseas registrar "{debt["name"]}" como gasto en el módulo de Gastos?'
        )
        dialog.add_response('no',  'No')
        dialog.add_response('yes', 'Sí, registrar')
        dialog.set_response_appearance('yes', Adw.ResponseAppearance.SUGGESTED)
        dialog.connect('response', self._on_register_expense_response, debt)
        dialog.present()

    def _on_register_expense_response(self, dialog, response_id, debt):
        dialog.destroy()
        self.refresh()
        if response_id == 'yes':
            from datetime import date
            self.db.add_expense(
                category_id=debt.get('category_id'),
                amount=debt['amount'],
                description=f"[Deuda pagada] {debt['name']}",
                date_str=date.today().isoformat(),
                payment_method_id=None,
                is_recurring=False
            )
            self.toast_cb('Gasto registrado automáticamente.')
            if self.on_expense_added:
                self.on_expense_added()

    # ------------------------------------------------------------------
    # DIALOGS CRUD
    # ------------------------------------------------------------------
    def open_add_dialog(self):
        dlg = DebtFormDialog(parent=self.parent_win, db=self.db)
        dlg.connect('response', self._on_form_response, None)
        dlg.present()

    def _edit(self, record):
        dlg = DebtFormDialog(parent=self.parent_win, db=self.db, record=record)
        dlg.connect('response', self._on_form_response, record)
        dlg.present()

    def _on_form_response(self, dialog, response_id, record):
        if response_id == Gtk.ResponseType.OK:
            data = dialog.get_data()
            if not data:
                return  # Validación falló: el dialog sigue abierto para corregir
            if record:
                self.db.update_debt(record['id'], **data)
                self.toast_cb('Deuda actualizada.')
            else:
                self.db.add_debt(**data)
                self.toast_cb('Deuda registrada.')
            self.refresh()
        GLib.idle_add(dialog.destroy)

    def _confirm_delete(self, record):
        dialog = Adw.MessageDialog(
            transient_for=self.parent_win,
            heading='Eliminar deuda',
            body=f'¿Eliminar "{record["name"]}"?'
        )
        dialog.add_response('cancel', 'Cancelar')
        dialog.add_response('delete', 'Eliminar')
        dialog.set_response_appearance('delete', Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.connect('response', self._on_delete_response, record)
        dialog.present()

    def _on_delete_response(self, dialog, response_id, record):
        GLib.idle_add(dialog.destroy)
        if response_id == 'delete':
            self.db.delete_debt(record['id'])
            self.toast_cb('Deuda eliminada.')
            self.refresh()

    def apply_search(self, query):
        self._search_query = query
        self.refresh()


# ------------------------------------------------------------------
# FORMULARIO
# ------------------------------------------------------------------
class DebtFormDialog(Gtk.Dialog):
    def __init__(self, parent, db, record=None):
        title = 'Editar Deuda' if record else 'Nueva Deuda'
        super().__init__(transient_for=parent, modal=True, title=title)
        self.db     = db
        self.record = record
        self.set_default_size(500, 520)
        self.add_button('Cancelar', Gtk.ResponseType.CANCEL)
        save_btn = self.add_button('Guardar', Gtk.ResponseType.OK)
        save_btn.add_css_class('suggested-action')

        content = self.get_content_area()
        content.set_spacing(10)
        content.set_margin_top(16)
        content.set_margin_bottom(16)
        content.set_margin_start(16)
        content.set_margin_end(16)

        date_fmt = self.db.get_setting('date_format') or 'dd/mm/yyyy'

        # Nombre
        self._name_entry = Gtk.Entry()
        self._name_entry.set_placeholder_text('Ej. Cuota préstamo bancario')
        content.append(self._labeled('Nombre *', self._name_entry))

        # Categoría
        self._cat_combo = Gtk.ComboBoxText()
        self._cat_combo.append('0', '— Sin categoría —')
        for c in self.db.get_expense_categories():
            self._cat_combo.append(str(c['id']), c['name'])
        self._cat_combo.set_active_id('0')
        content.append(self._labeled('Categoría', self._cat_combo))

        # Monto
        self._amount_entry = Gtk.Entry()
        self._amount_entry.set_placeholder_text('0')
        content.append(self._labeled('Monto *', self._amount_entry))

        # Fecha de vencimiento
        self._due_entry = Gtk.Entry()
        self._due_entry.set_placeholder_text(date_fmt)
        content.append(self._labeled(f'Fecha de vencimiento * ({date_fmt})', self._due_entry))

        # Días anticipación
        adj = Gtk.Adjustment(value=5, lower=1, upper=30, step_increment=1)
        self._days_spin = Gtk.SpinButton(adjustment=adj, climb_rate=1, digits=0)
        content.append(self._labeled('Días de anticipación', self._days_spin))

        # Correo para notificación
        self._email_entry = Gtk.Entry()
        self._email_entry.set_placeholder_text('correo@ejemplo.com')
        content.append(self._labeled('Correo de notificación', self._email_entry))

        # Notas
        self._notes_entry = Gtk.Entry()
        self._notes_entry.set_placeholder_text('Notas adicionales (opcional)')
        content.append(self._labeled('Notas', self._notes_entry))

        if record:
            self._load(record, date_fmt)

    def _labeled(self, label, widget):
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        lbl = Gtk.Label(label=label, xalign=0)
        lbl.set_size_request(200, -1)
        lbl.set_wrap(True)
        widget.set_hexpand(True)
        box.append(lbl)
        box.append(widget)
        return box

    def _load(self, r, date_fmt):
        self._name_entry.set_text(r.get('name') or '')
        if r.get('category_id'):
            self._cat_combo.set_active_id(str(r['category_id']))
        self._amount_entry.set_text(str(r['amount']))
        from utils.helpers import format_date_display
        self._due_entry.set_text(format_date_display(r['due_date'], date_fmt))
        self._days_spin.set_value(int(r.get('notify_days_before') or 5))
        self._email_entry.set_text(r.get('notify_email') or '')
        self._notes_entry.set_text(r.get('notes') or '')

    def get_data(self):
        date_fmt   = self.db.get_setting('date_format') or 'dd/mm/yyyy'
        name       = self._name_entry.get_text().strip()
        cat_id     = self._cat_combo.get_active_id()
        amount_str = self._amount_entry.get_text().strip().replace('.', '').replace(',', '.')
        due_iso    = parse_date_input(self._due_entry.get_text(), date_fmt)
        days       = int(self._days_spin.get_value())
        email      = self._email_entry.get_text().strip()
        notes      = self._notes_entry.get_text().strip()

        if not name:
            self._error('El nombre es obligatorio.')
            return None
        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError
        except ValueError:
            self._error('El monto debe ser un número mayor a 0.')
            return None
        if not due_iso:
            self._error(f'Ingresa la fecha en formato {date_fmt}.')
            return None

        return {
            'name':               name,
            'category_id':        int(cat_id) if cat_id and cat_id != '0' else None,
            'amount':             amount,
            'due_date':           due_iso,
            'notify_days_before': days,
            'notify_email':       email or None,
            'notes':              notes or None,
        }

    def _error(self, msg):
        dlg = Adw.MessageDialog(transient_for=self, heading='Error', body=msg)
        dlg.add_response('ok', 'OK')
        dlg.present()
