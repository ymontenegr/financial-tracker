#!/usr/bin/env python3
"""Módulo de Gastos — listado, filtros, Top 10 y CRUD."""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, GLib

from datetime import datetime
from utils.helpers import format_currency, format_date_display, today_display, parse_date_input


class ExpensesView(Gtk.Box):
    def __init__(self, db, toast_cb, parent_win):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.db         = db
        self.toast_cb   = toast_cb
        self.parent_win = parent_win

        now = datetime.now()
        self._year  = now.year
        self._month = now.month
        self._filter_cat    = None
        self._filter_method = None
        self._filter_recur  = False
        self._search_query  = ''

        self._build_toolbar()
        self._build_body()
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

        self._month_combo = Gtk.ComboBoxText()
        months = ['Enero','Febrero','Marzo','Abril','Mayo','Junio',
                  'Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre']
        for i, m in enumerate(months, 1):
            self._month_combo.append(str(i), m)
        self._month_combo.set_active_id(str(self._month))
        self._month_combo.connect('changed', self._on_filter)
        bar.append(self._month_combo)

        adj = Gtk.Adjustment(value=self._year, lower=2000, upper=2100, step_increment=1)
        self._year_spin = Gtk.SpinButton(adjustment=adj, climb_rate=1, digits=0)
        self._year_spin.set_numeric(True)
        self._year_spin.connect('value-changed', self._on_filter)
        bar.append(self._year_spin)

        self._cat_combo = Gtk.ComboBoxText()
        self._cat_combo.append('0', 'Todas las categorías')
        for c in self.db.get_expense_categories():
            self._cat_combo.append(str(c['id']), c['name'])
        self._cat_combo.set_active_id('0')
        self._cat_combo.connect('changed', self._on_filter)
        bar.append(self._cat_combo)

        self._method_combo = Gtk.ComboBoxText()
        self._method_combo.append('0', 'Todos los métodos')
        for m in self.db.get_payment_methods():
            self._method_combo.append(str(m['id']), m['name'])
        self._method_combo.set_active_id('0')
        self._method_combo.connect('changed', self._on_filter)
        bar.append(self._method_combo)

        self._recur_check = Gtk.CheckButton(label='Solo recurrentes')
        self._recur_check.connect('toggled', self._on_filter)
        bar.append(self._recur_check)

        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        bar.append(spacer)

        add_btn = Gtk.Button(label='+ Agregar Gasto')
        add_btn.add_css_class('suggested-action')
        add_btn.connect('clicked', lambda _: self.open_add_dialog())
        bar.append(add_btn)

        self.append(bar)

    def _on_filter(self, widget=None):
        self._month = int(self._month_combo.get_active_id())
        self._year  = self._year_spin.get_value_as_int()
        cat_id      = self._cat_combo.get_active_id()
        method_id   = self._method_combo.get_active_id()
        self._filter_cat    = int(cat_id)    if cat_id    and cat_id    != '0' else None
        self._filter_method = int(method_id) if method_id and method_id != '0' else None
        self._filter_recur  = self._recur_check.get_active()
        self.refresh()

    # ------------------------------------------------------------------
    # BODY: lista + panel Top 10
    # ------------------------------------------------------------------
    def _build_body(self):
        body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        body.set_vexpand(True)
        body.set_margin_start(16)
        body.set_margin_end(16)
        self.append(body)

        # Lista de gastos
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.set_hexpand(True)
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        body.append(scrolled)

        self._listbox = Gtk.ListBox()
        self._listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self._listbox.add_css_class('boxed-list')
        scrolled.set_child(self._listbox)

        # Panel Top 10 (derecha)
        self._top10_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self._top10_box.set_size_request(260, -1)
        self._top10_box.add_css_class('top10-panel')
        body.append(self._top10_box)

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
        self._total_label.add_css_class('amount-expense')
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
        # Limpiar lista
        child = self._listbox.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._listbox.remove(child)
            child = nxt

        currency = self.db.get_setting('currency') or 'COP'
        symbol   = self.db.get_setting('currency_symbol') or '$'
        date_fmt = self.db.get_setting('date_format') or 'dd/mm/yyyy'

        records = self.db.get_expenses(
            self._year, self._month,
            category_id=self._filter_cat,
            payment_method_id=self._filter_method,
            recurring_only=self._filter_recur
        )

        if self._search_query:
            q = self._search_query.lower()
            records = [r for r in records
                       if q in (r.get('description') or '').lower()
                       or q in (r.get('category_name') or '').lower()]

        total = sum(r['amount'] for r in records)

        if not records:
            row = Adw.ActionRow(title='Sin gastos para este período')
            self._listbox.append(row)
        else:
            for r in records:
                self._listbox.append(self._expense_row(r, symbol, currency, date_fmt))

        self._total_label.set_text(f'Total: {format_currency(total, symbol, currency)}')
        self._count_label.set_text(f'{len(records)} registro(s)')
        self._refresh_top10(symbol, currency)

    def _expense_row(self, r, symbol, currency, date_fmt):
        recur_badge = ' 🔁' if r.get('is_recurring') else ''
        row = Adw.ActionRow(
            title=r.get('description') or '(Sin descripción)',
            subtitle=(f"{format_date_display(r['date'], date_fmt)} · "
                      f"{r.get('category_name','—')} · "
                      f"{r.get('method_name','—')}{recur_badge}")
        )
        amount_lbl = Gtk.Label(label=format_currency(r['amount'], symbol, currency))
        amount_lbl.add_css_class('amount-expense')
        amount_lbl.set_valign(Gtk.Align.CENTER)
        row.add_suffix(amount_lbl)

        dup_btn = Gtk.Button(icon_name='edit-copy-symbolic')
        dup_btn.set_tooltip_text('Duplicar')
        dup_btn.set_valign(Gtk.Align.CENTER)
        dup_btn.add_css_class('flat')
        dup_btn.connect('clicked', lambda _: self._duplicate(r))
        row.add_suffix(dup_btn)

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

    def _refresh_top10(self, symbol, currency):
        child = self._top10_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._top10_box.remove(child)
            child = nxt

        title = Gtk.Label(label='Top 10 Categorías\n(últimos 3 meses)', xalign=0)
        title.add_css_class('section-title')
        title.set_margin_bottom(8)
        self._top10_box.append(title)

        top10 = self.db.get_top_categories(3)
        if not top10:
            self._top10_box.append(Gtk.Label(label='Sin datos suficientes'))
            return

        max_freq = top10[0]['frequency'] if top10 else 1

        for i, cat in enumerate(top10, 1):
            row_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            row_box.set_margin_bottom(6)

            header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            rank_lbl = Gtk.Label(label=f'#{i}', xalign=0)
            rank_lbl.set_size_request(28, -1)
            rank_lbl.add_css_class('dim-label')
            header.append(rank_lbl)

            name_lbl = Gtk.Label(label=cat['name'], xalign=0)
            name_lbl.set_hexpand(True)
            name_lbl.set_ellipsize(3)  # PANGO_ELLIPSIZE_END
            header.append(name_lbl)

            freq_lbl = Gtk.Label(label=f"{cat['frequency']}x", xalign=1)
            freq_lbl.add_css_class('dim-label')
            header.append(freq_lbl)

            row_box.append(header)

            progress = Gtk.ProgressBar()
            progress.set_fraction(cat['frequency'] / max_freq)
            row_box.append(progress)

            total_lbl = Gtk.Label(
                label=format_currency(cat['total'], symbol, currency),
                xalign=1
            )
            total_lbl.add_css_class('dim-label')
            row_box.append(total_lbl)

            self._top10_box.append(row_box)

    # ------------------------------------------------------------------
    # DIALOGS
    # ------------------------------------------------------------------
    def open_add_dialog(self):
        dlg = ExpenseFormDialog(parent=self.parent_win, db=self.db)
        dlg.connect('response', self._on_form_response, None)
        dlg.present()

    def _edit(self, record):
        dlg = ExpenseFormDialog(parent=self.parent_win, db=self.db, record=record)
        dlg.connect('response', self._on_form_response, record)
        dlg.present()

    def _on_form_response(self, dialog, response_id, record):
        if response_id == Gtk.ResponseType.OK:
            data = dialog.get_data()
            if not data:
                return
            if record:
                self.db.update_expense(record['id'], **data)
                self.toast_cb('Gasto actualizado.')
            else:
                self.db.add_expense(**data)
                self.toast_cb('Gasto registrado.')
            self.refresh()
        GLib.idle_add(dialog.destroy)

    def _duplicate(self, record):
        self.db.duplicate_expense(record['id'])
        self.toast_cb('Gasto duplicado.')
        self.refresh()

    def _confirm_delete(self, record):
        dialog = Adw.MessageDialog(
            transient_for=self.parent_win,
            heading='Eliminar gasto',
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
            self.db.delete_expense(record['id'])
            self.toast_cb('Gasto eliminado.')
            self.refresh()

    def apply_search(self, query):
        self._search_query = query
        self.refresh()


# ------------------------------------------------------------------
# FORMULARIO
# ------------------------------------------------------------------
class ExpenseFormDialog(Gtk.Dialog):
    def __init__(self, parent, db, record=None):
        title = 'Editar Gasto' if record else 'Nuevo Gasto'
        super().__init__(transient_for=parent, modal=True, title=title)
        self.db     = db
        self.record = record
        self.set_default_size(480, 420)
        self.add_button('Cancelar', Gtk.ResponseType.CANCEL)
        save_btn = self.add_button('Guardar', Gtk.ResponseType.OK)
        save_btn.add_css_class('suggested-action')

        content = self.get_content_area()
        content.set_spacing(12)
        content.set_margin_top(16)
        content.set_margin_bottom(16)
        content.set_margin_start(16)
        content.set_margin_end(16)

        date_fmt = self.db.get_setting('date_format') or 'dd/mm/yyyy'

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

        # Descripción (obligatoria)
        self._desc_entry = Gtk.Entry()
        self._desc_entry.set_placeholder_text('Descripción del gasto (obligatorio)')
        content.append(self._labeled('Descripción *', self._desc_entry))

        # Recurrente — CheckButton como fila destacada
        self._recur_switch = Gtk.CheckButton()
        recur_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        recur_row.set_margin_top(4)
        recur_icon = Gtk.Image.new_from_icon_name('media-playlist-repeat-symbolic')
        recur_icon.set_pixel_size(16)
        recur_icon.set_opacity(0.6)
        recur_lbl = Gtk.Label(label='Este gasto se repite mensualmente', xalign=0)
        recur_lbl.set_hexpand(True)
        recur_lbl.add_css_class('dim-label')
        recur_row.append(recur_icon)
        recur_row.append(recur_lbl)
        recur_row.append(self._recur_switch)
        content.append(recur_row)

        if record:
            self._load(record, date_fmt)

    def _labeled(self, label, widget):
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        lbl = Gtk.Label(label=label, xalign=0)
        lbl.set_size_request(170, -1)
        widget.set_hexpand(True)
        box.append(lbl)
        box.append(widget)
        return box

    def _load(self, r, date_fmt):
        if r.get('category_id'):
            self._cat_combo.set_active_id(str(r['category_id']))
        self._amount_entry.set_text(str(r['amount']))
        from utils.helpers import format_date_display
        self._date_entry.set_text(format_date_display(r['date'], date_fmt))
        if r.get('payment_method_id'):
            self._method_combo.set_active_id(str(r['payment_method_id']))
        self._desc_entry.set_text(r.get('description') or '')
        self._recur_switch.set_active(bool(r.get('is_recurring')))

    def get_data(self):
        date_fmt   = self.db.get_setting('date_format') or 'dd/mm/yyyy'
        cat_id     = self._cat_combo.get_active_id()
        amount_str = self._amount_entry.get_text().strip().replace('.', '').replace(',', '.')
        date_iso   = parse_date_input(self._date_entry.get_text(), date_fmt)
        method_id  = self._method_combo.get_active_id()
        desc       = self._desc_entry.get_text().strip()
        is_recur   = self._recur_switch.get_active()

        if not desc:
            self._error('La descripción es obligatoria.')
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
            'category_id':       int(cat_id) if cat_id and cat_id != '0' else None,
            'amount':            amount,
            'description':       desc,
            'date_str':          date_iso,
            'payment_method_id': int(method_id) if method_id and method_id != '0' else None,
            'is_recurring':      is_recur,
        }

    def _error(self, msg):
        dlg = Adw.MessageDialog(transient_for=self, heading='Error', body=msg)
        dlg.add_response('ok', 'OK')
        dlg.present()
