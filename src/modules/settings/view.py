#!/usr/bin/env python3
"""
Módulo de Configuración — Panel completo con pestañas.
Categorías, Tipos Ingreso, Métodos Pago, Estados Deuda,
Presupuestos, SMTP, General, Respaldo.
"""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, GLib

import os
from datetime import datetime
from utils.helpers import format_currency


class SettingsView(Gtk.Box):
    def __init__(self, db, toast_cb, on_settings_changed=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.db                  = db
        self.toast_cb            = toast_cb
        self.on_settings_changed = on_settings_changed

        notebook = Gtk.Notebook()
        notebook.set_vexpand(True)
        notebook.set_margin_top(8)
        notebook.set_margin_start(8)
        notebook.set_margin_end(8)
        notebook.set_margin_bottom(8)
        self.append(notebook)

        tabs = [
            ('Categorías Gasto',  self._tab_expense_categories),
            ('Tipos de Ingreso',  self._tab_income_types),
            ('Métodos de Pago',   self._tab_payment_methods),
            ('Estados de Deuda',  self._tab_debt_statuses),
            ('Presupuestos',      self._tab_budgets),
            ('Correo SMTP',       self._tab_smtp),
            ('General',           self._tab_general),
            ('Respaldo',          self._tab_backup),
            ('Notif. enviadas',   self._tab_notification_log),
        ]
        for label, builder in tabs:
            page = builder()
            notebook.append_page(page, Gtk.Label(label=label))

    def refresh(self):
        pass  # Las pestañas se cargan al construirse; el usuario puede reabrir

    # ==================================================================
    # PESTAÑA: CATEGORÍAS DE GASTO
    # ==================================================================
    def _tab_expense_categories(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_top(12)
        box.set_margin_start(16)
        box.set_margin_end(16)
        box.set_margin_bottom(12)

        # Formulario agregar
        add_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        name_e = Gtk.Entry()
        name_e.set_placeholder_text('Nombre de categoría')
        name_e.set_hexpand(True)

        color_btn = Gtk.ColorButton()
        color_btn.set_tooltip_text('Color')
        from gi.repository import Gdk
        rgba = Gdk.RGBA()
        rgba.parse('#4F8EF7')
        color_btn.set_rgba(rgba)

        add_btn = Gtk.Button(label='Agregar')
        add_btn.add_css_class('suggested-action')

        add_box.append(name_e)
        add_box.append(color_btn)
        add_box.append(add_btn)
        box.append(add_box)

        # Lista
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        listbox = Gtk.ListBox()
        listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        listbox.add_css_class('boxed-list')
        scrolled.set_child(listbox)
        box.append(scrolled)

        def refresh_list():
            child = listbox.get_first_child()
            while child:
                nxt = child.get_next_sibling()
                listbox.remove(child)
                child = nxt
            for cat in self.db.get_expense_categories(active_only=False):
                row = self._cat_row(cat, listbox, refresh_list)
                listbox.append(row)

        def on_add(_):
            name = name_e.get_text().strip()
            if not name:
                return
            color = self._rgba_to_hex(color_btn.get_rgba())
            self.db.add_expense_category(name, color=color)
            name_e.set_text('')
            refresh_list()
            self.toast_cb(f'Categoría "{name}" agregada.')

        add_btn.connect('clicked', on_add)
        refresh_list()
        return box

    def _rgba_to_hex(self, rgba):
        r = int(rgba.red   * 255)
        g = int(rgba.green * 255)
        b = int(rgba.blue  * 255)
        return f'#{r:02X}{g:02X}{b:02X}'

    def _cat_row(self, cat, listbox, refresh_fn):
        row = Adw.ActionRow(title=cat['name'])

        # Color badge
        color_box = Gtk.Box()
        color_box.set_size_request(16, 16)
        color_box.set_valign(Gtk.Align.CENTER)
        color_box.set_tooltip_text(cat.get('color', ''))
        row.add_prefix(color_box)

        # Estado
        active_lbl = Gtk.Label(label='Activa' if cat['is_active'] else 'Inactiva')
        active_lbl.set_valign(Gtk.Align.CENTER)
        active_lbl.add_css_class('dim-label')
        row.add_suffix(active_lbl)

        # Toggle activa/inactiva
        toggle = Gtk.Switch()
        toggle.set_active(bool(cat['is_active']))
        toggle.set_valign(Gtk.Align.CENTER)
        toggle.connect('notify::active', lambda sw, _: (
            self.db.update_expense_category(
                cat['id'], cat['name'], cat.get('icon', 'tag-symbolic'),
                cat.get('color', '#4F8EF7'), sw.get_active()
            ),
            refresh_fn()
        ))
        row.add_suffix(toggle)

        # Editar nombre
        edit_btn = Gtk.Button(icon_name='edit-symbolic')
        edit_btn.set_tooltip_text('Editar')
        edit_btn.set_valign(Gtk.Align.CENTER)
        edit_btn.add_css_class('flat')
        edit_btn.connect('clicked', lambda _: self._edit_cat_dialog(cat, refresh_fn))
        row.add_suffix(edit_btn)

        # Eliminar (solo si no tiene registros)
        del_btn = Gtk.Button(icon_name='user-trash-symbolic')
        del_btn.set_tooltip_text('Eliminar (solo si sin registros)')
        del_btn.set_valign(Gtk.Align.CENTER)
        del_btn.add_css_class('flat')
        del_btn.add_css_class('destructive-action')
        del_btn.connect('clicked', lambda _: self._delete_cat(cat, refresh_fn))
        row.add_suffix(del_btn)

        return row

    def _edit_cat_dialog(self, cat, refresh_fn):
        dlg = Gtk.Dialog(title='Editar Categoría', transient_for=self.get_root(), modal=True)
        dlg.add_button('Cancelar', Gtk.ResponseType.CANCEL)
        dlg.add_button('Guardar',  Gtk.ResponseType.OK)

        box = dlg.get_content_area()
        box.set_spacing(10)
        box.set_margin_top(16)
        box.set_margin_start(16)
        box.set_margin_end(16)
        box.set_margin_bottom(16)

        name_e = Gtk.Entry()
        name_e.set_text(cat['name'])
        box.append(name_e)

        from gi.repository import Gdk
        color_btn = Gtk.ColorButton()
        rgba = Gdk.RGBA()
        rgba.parse(cat.get('color') or '#4F8EF7')
        color_btn.set_rgba(rgba)
        box.append(color_btn)

        def on_response(d, r):
            if r == Gtk.ResponseType.OK:
                new_name  = name_e.get_text().strip()
                new_color = self._rgba_to_hex(color_btn.get_rgba())
                if new_name:
                    self.db.update_expense_category(
                        cat['id'], new_name, cat.get('icon', 'tag-symbolic'), new_color, cat['is_active']
                    )
                    refresh_fn()
                    self.toast_cb('Categoría actualizada.')
            d.destroy()

        dlg.connect('response', on_response)
        dlg.present()

    def _delete_cat(self, cat, refresh_fn):
        if not self.db.can_delete_expense_category(cat['id']):
            self.toast_cb('No se puede eliminar: tiene registros asociados. Desactívala.')
            return
        dlg = Adw.MessageDialog(
            transient_for=self.get_root(),
            heading='Eliminar categoría',
            body=f'¿Eliminar "{cat["name"]}"?'
        )
        dlg.add_response('cancel', 'Cancelar')
        dlg.add_response('delete', 'Eliminar')
        dlg.set_response_appearance('delete', Adw.ResponseAppearance.DESTRUCTIVE)

        def on_response(d, r):
            d.destroy()
            if r == 'delete':
                self.db.delete_expense_category(cat['id'])
                refresh_fn()
                self.toast_cb('Categoría eliminada.')

        dlg.connect('response', on_response)
        dlg.present()

    # ==================================================================
    # PESTAÑA: TIPOS DE INGRESO
    # ==================================================================
    def _tab_income_types(self):
        return self._simple_master_tab(
            get_fn=lambda: self.db.get_income_types(active_only=False),
            add_fn=lambda name: self.db.add_income_type(name),
            update_fn=lambda id_, name, is_active: self.db.update_income_type(
                id_, name, 'wallet-symbolic', is_active
            ),
            delete_fn=self.db.delete_income_type,
            label='Tipo de ingreso',
        )

    # ==================================================================
    # PESTAÑA: MÉTODOS DE PAGO
    # ==================================================================
    def _tab_payment_methods(self):
        return self._simple_master_tab(
            get_fn=lambda: self.db.get_payment_methods(active_only=False),
            add_fn=lambda name: self.db.add_payment_method(name),
            update_fn=lambda id_, name, is_active: self.db.update_payment_method(
                id_, name, 'credit-card-symbolic', is_active
            ),
            delete_fn=None,  # no se eliminan métodos de pago
            label='Método de pago',
        )

    def _simple_master_tab(self, get_fn, add_fn, update_fn, delete_fn, label):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_top(12)
        box.set_margin_start(16)
        box.set_margin_end(16)
        box.set_margin_bottom(12)

        add_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        name_e  = Gtk.Entry()
        name_e.set_placeholder_text(f'Nuevo {label.lower()}')
        name_e.set_hexpand(True)
        add_btn = Gtk.Button(label='Agregar')
        add_btn.add_css_class('suggested-action')
        add_box.append(name_e)
        add_box.append(add_btn)
        box.append(add_box)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        listbox = Gtk.ListBox()
        listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        listbox.add_css_class('boxed-list')
        scrolled.set_child(listbox)
        box.append(scrolled)

        def refresh_list():
            child = listbox.get_first_child()
            while child:
                nxt = child.get_next_sibling()
                listbox.remove(child)
                child = nxt
            for item in get_fn():
                row = Adw.ActionRow(title=item['name'])
                toggle = Gtk.Switch()
                toggle.set_active(bool(item.get('is_active', 1)))
                toggle.set_valign(Gtk.Align.CENTER)
                iid = item['id']
                iname = item['name']
                toggle.connect('notify::active', lambda sw, _, _id=iid, _nm=iname: (
                    update_fn(_id, _nm, sw.get_active()),
                    refresh_list()
                ))
                row.add_suffix(toggle)

                edit_btn = Gtk.Button(icon_name='edit-symbolic')
                edit_btn.add_css_class('flat')
                edit_btn.set_valign(Gtk.Align.CENTER)

                def make_edit(it):
                    def on_edit(_):
                        self._edit_name_dialog(it['name'], lambda new_name: (
                            update_fn(it['id'], new_name, it.get('is_active', 1)),
                            refresh_list(),
                            self.toast_cb(f'{label} actualizado.')
                        ))
                    return on_edit

                edit_btn.connect('clicked', make_edit(item))
                row.add_suffix(edit_btn)

                if delete_fn:
                    del_btn = Gtk.Button(icon_name='user-trash-symbolic')
                    del_btn.add_css_class('flat')
                    del_btn.add_css_class('destructive-action')
                    del_btn.set_valign(Gtk.Align.CENTER)

                    def make_delete(it):
                        def on_delete(_):
                            delete_fn(it['id'])
                            refresh_list()
                            self.toast_cb(f'{label} eliminado.')
                        return on_delete

                    del_btn.connect('clicked', make_delete(item))
                    row.add_suffix(del_btn)

                listbox.append(row)

        def on_add(_):
            name = name_e.get_text().strip()
            if not name:
                return
            add_fn(name)
            name_e.set_text('')
            refresh_list()
            self.toast_cb(f'{label} "{name}" agregado.')

        add_btn.connect('clicked', on_add)
        refresh_list()
        return box

    def _edit_name_dialog(self, current_name, on_save):
        dlg = Gtk.Dialog(title='Editar nombre', transient_for=self.get_root(), modal=True)
        dlg.add_button('Cancelar', Gtk.ResponseType.CANCEL)
        dlg.add_button('Guardar',  Gtk.ResponseType.OK)

        box = dlg.get_content_area()
        box.set_margin_top(16)
        box.set_margin_start(16)
        box.set_margin_end(16)
        box.set_margin_bottom(16)

        entry = Gtk.Entry()
        entry.set_text(current_name)
        box.append(entry)

        def on_response(d, r):
            if r == Gtk.ResponseType.OK:
                new_name = entry.get_text().strip()
                if new_name:
                    on_save(new_name)
            d.destroy()

        dlg.connect('response', on_response)
        dlg.present()

    # ==================================================================
    # PESTAÑA: ESTADOS DE DEUDA
    # ==================================================================
    def _tab_debt_statuses(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_top(12)
        box.set_margin_start(16)
        box.set_margin_end(16)

        info = Gtk.Label(label='Los 3 estados base no pueden eliminarse. Solo editar nombre y color.', xalign=0)
        info.add_css_class('dim-label')
        box.append(info)

        listbox = Gtk.ListBox()
        listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        listbox.add_css_class('boxed-list')
        box.append(listbox)

        def refresh_list():
            child = listbox.get_first_child()
            while child:
                nxt = child.get_next_sibling()
                listbox.remove(child)
                child = nxt
            for s in self.db.get_debt_statuses():
                row = Adw.ActionRow(title=s['name'], subtitle=s.get('color', ''))
                edit_btn = Gtk.Button(icon_name='edit-symbolic')
                edit_btn.add_css_class('flat')
                edit_btn.set_valign(Gtk.Align.CENTER)

                def make_edit(st):
                    def on_edit(_):
                        self._edit_status_dialog(st, refresh_list)
                    return on_edit

                edit_btn.connect('clicked', make_edit(s))
                row.add_suffix(edit_btn)
                listbox.append(row)

        refresh_list()
        return box

    def _edit_status_dialog(self, status, refresh_fn):
        dlg = Gtk.Dialog(title='Editar Estado', transient_for=self.get_root(), modal=True)
        dlg.add_button('Cancelar', Gtk.ResponseType.CANCEL)
        dlg.add_button('Guardar',  Gtk.ResponseType.OK)

        box = dlg.get_content_area()
        box.set_spacing(10)
        box.set_margin_top(16)
        box.set_margin_start(16)
        box.set_margin_end(16)
        box.set_margin_bottom(16)

        name_e = Gtk.Entry()
        name_e.set_text(status['name'])
        box.append(name_e)

        from gi.repository import Gdk
        color_btn = Gtk.ColorButton()
        rgba = Gdk.RGBA()
        rgba.parse(status.get('color') or '#F39C12')
        color_btn.set_rgba(rgba)
        box.append(color_btn)

        def on_response(d, r):
            if r == Gtk.ResponseType.OK:
                new_name  = name_e.get_text().strip()
                new_color = self._rgba_to_hex(color_btn.get_rgba())
                if new_name:
                    self.db.update_debt_status(status['id'], new_name, new_color)
                    refresh_fn()
                    self.toast_cb('Estado actualizado.')
            d.destroy()

        dlg.connect('response', on_response)
        dlg.present()

    # ==================================================================
    # PESTAÑA: PRESUPUESTOS
    # ==================================================================
    def _tab_budgets(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_top(12)
        box.set_margin_start(16)
        box.set_margin_end(16)
        box.set_margin_bottom(12)

        now = datetime.now()

        # Filtro mes/año
        filter_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        month_combo = Gtk.ComboBoxText()
        months = ['Enero','Febrero','Marzo','Abril','Mayo','Junio',
                  'Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre']
        for i, m in enumerate(months, 1):
            month_combo.append(str(i), m)
        month_combo.set_active_id(str(now.month))

        adj = Gtk.Adjustment(value=now.year, lower=2000, upper=2100, step_increment=1)
        year_spin = Gtk.SpinButton(adjustment=adj, climb_rate=1, digits=0)
        year_spin.set_numeric(True)

        filter_box.append(Gtk.Label(label='Mes:'))
        filter_box.append(month_combo)
        filter_box.append(Gtk.Label(label='Año:'))
        filter_box.append(year_spin)

        reload_btn = Gtk.Button(label='Cargar')
        filter_box.append(reload_btn)
        box.append(filter_box)

        # Info
        info = Gtk.Label(label='Define un presupuesto máximo mensual por categoría.', xalign=0)
        info.add_css_class('dim-label')
        box.append(info)

        # Lista de categorías con presupuesto
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        listbox = Gtk.ListBox()
        listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        listbox.add_css_class('boxed-list')
        scrolled.set_child(listbox)
        box.append(scrolled)

        def refresh_budgets():
            child = listbox.get_first_child()
            while child:
                nxt = child.get_next_sibling()
                listbox.remove(child)
                child = nxt

            year  = year_spin.get_value_as_int()
            month = int(month_combo.get_active_id())
            goals = {g['category_id']: g for g in self.db.get_budget_goals(year, month)}
            currency = self.db.get_setting('currency') or 'COP'
            symbol   = self.db.get_setting('currency_symbol') or '$'
            expense_totals = {
                r['category_id']: r['total']
                for r in self.db.get_expense_by_category(year, month)
            }

            for cat in self.db.get_expense_categories():
                goal  = goals.get(cat['id'])
                spent = expense_totals.get(cat['id'], 0)
                budget_val = goal['amount'] if goal else 0

                row = Adw.ActionRow(title=cat['name'])

                # % ejecución
                if budget_val > 0:
                    pct = min(spent / budget_val * 100, 100)
                    pct_lbl = Gtk.Label(label=f'{pct:.0f}%')
                    pct_lbl.set_valign(Gtk.Align.CENTER)
                    if pct >= 100:
                        pct_lbl.add_css_class('budget-exceeded')
                    elif pct >= 80:
                        pct_lbl.add_css_class('budget-warning')
                    else:
                        pct_lbl.add_css_class('budget-ok')
                    row.add_suffix(pct_lbl)
                    row.set_subtitle(f'Gastado: {format_currency(spent, symbol, currency)} / {format_currency(budget_val, symbol, currency)}')

                # SpinButton para editar presupuesto
                adj2 = Gtk.Adjustment(value=budget_val, lower=0, upper=99999999, step_increment=10000)
                spin = Gtk.SpinButton(adjustment=adj2, climb_rate=1000, digits=0)
                spin.set_numeric(True)
                spin.set_valign(Gtk.Align.CENTER)
                spin.set_size_request(120, -1)

                def make_save(c_id, sp):
                    def on_change(_):
                        val = sp.get_value()
                        yr  = year_spin.get_value_as_int()
                        mo  = int(month_combo.get_active_id())
                        if val > 0:
                            self.db.set_budget_goal(c_id, yr, mo, val)
                        # Diferir la reconstrucción al siguiente ciclo del main loop
                        # para no destruir el widget que aún está procesando el evento
                        GLib.idle_add(refresh_budgets)
                    return on_change

                spin.connect('value-changed', make_save(cat['id'], spin))
                row.add_suffix(spin)
                listbox.append(row)

        reload_btn.connect('clicked', lambda _: refresh_budgets())
        refresh_budgets()
        return box

    # ==================================================================
    # PESTAÑA: SMTP
    # ==================================================================
    def _tab_smtp(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_top(12)
        box.set_margin_start(16)
        box.set_margin_end(16)
        box.set_margin_bottom(12)

        group = Adw.PreferencesGroup(title='Configuración SMTP')
        box.append(group)

        self._smtp_server   = Adw.EntryRow(title='Servidor SMTP')
        self._smtp_port     = Adw.EntryRow(title='Puerto')
        self._smtp_user     = Adw.EntryRow(title='Usuario (correo remitente)')
        self._smtp_password = Adw.PasswordEntryRow(title='Contraseña de aplicación')
        self._smtp_recipient= Adw.EntryRow(title='Correo destinatario por defecto')

        group.add(self._smtp_server)
        group.add(self._smtp_port)
        group.add(self._smtp_user)
        group.add(self._smtp_password)
        group.add(self._smtp_recipient)

        # Cargar valores
        self._smtp_server.set_text(self.db.get_setting('smtp_server') or '')
        self._smtp_port.set_text(self.db.get_setting('smtp_port') or '587')
        self._smtp_user.set_text(self.db.get_setting('smtp_user') or '')
        self._smtp_password.set_text(self.db.get_smtp_password())
        self._smtp_recipient.set_text(self.db.get_setting('smtp_recipient') or '')

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)

        save_btn = Gtk.Button(label='Guardar configuración')
        save_btn.add_css_class('suggested-action')
        save_btn.connect('clicked', self._on_save_smtp)
        btn_box.append(save_btn)

        test_btn = Gtk.Button(label='Enviar correo de prueba')
        test_btn.connect('clicked', self._on_test_email)
        btn_box.append(test_btn)

        box.append(btn_box)

        # Historial de notificaciones (resumen)
        return box

    def _on_save_smtp(self, btn):
        self.db.set_setting('smtp_server',    self._smtp_server.get_text().strip())
        self.db.set_setting('smtp_port',      self._smtp_port.get_text().strip() or '587')
        self.db.set_setting('smtp_user',      self._smtp_user.get_text().strip())
        self.db.set_setting('smtp_recipient', self._smtp_recipient.get_text().strip())
        self.db.set_smtp_password(self._smtp_password.get_text())
        self.toast_cb('Configuración SMTP guardada.')

    def _on_test_email(self, btn):
        from modules.notifications.notifier import Notifier
        server   = self._smtp_server.get_text().strip()
        port     = self._smtp_port.get_text().strip() or '587'
        user     = self._smtp_user.get_text().strip()
        password = self._smtp_password.get_text()
        recipient= self._smtp_recipient.get_text().strip()

        if not all([server, user, password, recipient]):
            self.toast_cb('Completa todos los campos SMTP.')
            return

        notifier = Notifier(self.db)
        ok, msg  = notifier.send_test_email(server, port, user, password, recipient)
        self.toast_cb(msg if ok else f'Error: {msg}')

    # ==================================================================
    # PESTAÑA: GENERAL
    # ==================================================================
    def _tab_general(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_top(12)
        box.set_margin_start(16)
        box.set_margin_end(16)
        box.set_margin_bottom(12)

        group = Adw.PreferencesGroup(title='Configuración General')
        box.append(group)

        # Nombre usuario
        self._user_name_row = Adw.EntryRow(title='Nombre de usuario')
        self._user_name_row.set_text(self.db.get_setting('user_name') or 'Usuario')
        group.add(self._user_name_row)

        # Moneda
        self._currency_row = Adw.ComboRow(title='Moneda')
        currencies = Gtk.StringList.new(['COP', 'USD', 'EUR'])
        self._currency_row.set_model(currencies)
        curr = self.db.get_setting('currency') or 'COP'
        self._currency_row.set_selected(['COP', 'USD', 'EUR'].index(curr) if curr in ['COP', 'USD', 'EUR'] else 0)
        group.add(self._currency_row)

        # Símbolo
        self._symbol_row = Adw.EntryRow(title='Símbolo de moneda')
        self._symbol_row.set_text(self.db.get_setting('currency_symbol') or '$')
        group.add(self._symbol_row)

        # Formato fecha
        self._date_fmt_row = Adw.ComboRow(title='Formato de fecha')
        date_fmts = Gtk.StringList.new(['dd/mm/yyyy', 'mm/dd/yyyy'])
        self._date_fmt_row.set_model(date_fmts)
        dfmt = self.db.get_setting('date_format') or 'dd/mm/yyyy'
        self._date_fmt_row.set_selected(0 if dfmt == 'dd/mm/yyyy' else 1)
        group.add(self._date_fmt_row)

        # Saldo inicial
        self._balance_row = Adw.EntryRow(title='Saldo inicial de referencia')
        self._balance_row.set_text(self.db.get_setting('initial_balance') or '0')
        group.add(self._balance_row)

        # Tema
        self._theme_row = Adw.ComboRow(title='Tema visual')
        themes = Gtk.StringList.new(['Claro', 'Oscuro'])
        self._theme_row.set_model(themes)
        theme = self.db.get_setting('theme') or 'light'
        self._theme_row.set_selected(0 if theme == 'light' else 1)
        group.add(self._theme_row)

        save_btn = Gtk.Button(label='Guardar configuración general')
        save_btn.add_css_class('suggested-action')
        save_btn.connect('clicked', self._on_save_general)
        box.append(save_btn)

        return box

    def _on_save_general(self, btn):
        currencies = ['COP', 'USD', 'EUR']
        date_fmts  = ['dd/mm/yyyy', 'mm/dd/yyyy']
        themes     = ['light', 'dark']

        self.db.set_setting('user_name',       self._user_name_row.get_text().strip() or 'Usuario')
        self.db.set_setting('currency',        currencies[self._currency_row.get_selected()])
        self.db.set_setting('currency_symbol', self._symbol_row.get_text().strip() or '$')
        self.db.set_setting('date_format',     date_fmts[self._date_fmt_row.get_selected()])
        self.db.set_setting('initial_balance', self._balance_row.get_text().strip() or '0')
        self.db.set_setting('theme',           themes[self._theme_row.get_selected()])

        self.toast_cb('Configuración general guardada.')
        if self.on_settings_changed:
            self.on_settings_changed()

    # ==================================================================
    # PESTAÑA: RESPALDO
    # ==================================================================
    def _tab_backup(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(12)
        box.set_margin_start(16)
        box.set_margin_end(16)
        box.set_margin_bottom(12)

        info = Gtk.Label(
            label='Exporta o restaura tu base de datos completa.\n'
                  'El archivo contiene todos tus ingresos, gastos, deudas y configuración.',
            xalign=0, wrap=True
        )
        box.append(info)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)

        export_btn = Gtk.Button(label='Exportar base de datos (.db)')
        export_btn.add_css_class('suggested-action')
        export_btn.connect('clicked', self._on_export_db)
        btn_box.append(export_btn)

        import_btn = Gtk.Button(label='Restaurar desde respaldo')
        import_btn.add_css_class('destructive-action')
        import_btn.connect('clicked', self._on_import_db)
        btn_box.append(import_btn)

        box.append(btn_box)

        # Historial de respaldos
        backup_dir = os.path.expanduser('~/.local/share/financial-tracker/backups')
        os.makedirs(backup_dir, exist_ok=True)

        sep = Gtk.Separator()
        box.append(sep)

        hist_label = Gtk.Label(label='Últimos respaldos:', xalign=0)
        hist_label.add_css_class('section-title')
        box.append(hist_label)

        self._backup_listbox = Gtk.ListBox()
        self._backup_listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self._backup_listbox.add_css_class('boxed-list')
        box.append(self._backup_listbox)

        self._refresh_backup_list(backup_dir)
        return box

    def _refresh_backup_list(self, backup_dir):
        child = self._backup_listbox.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._backup_listbox.remove(child)
            child = nxt

        backups = sorted(
            [f for f in os.listdir(backup_dir) if f.endswith('.db')],
            reverse=True
        )[:5]

        if not backups:
            self._backup_listbox.append(Adw.ActionRow(title='Sin respaldos aún'))
            return

        for fname in backups:
            fpath = os.path.join(backup_dir, fname)
            size  = os.path.getsize(fpath)
            row   = Adw.ActionRow(
                title=fname,
                subtitle=f'{size // 1024} KB — {datetime.fromtimestamp(os.path.getmtime(fpath)).strftime("%d/%m/%Y %H:%M")}'
            )
            self._backup_listbox.append(row)

    def _on_export_db(self, btn):
        backup_dir = os.path.expanduser('~/.local/share/financial-tracker/backups')
        os.makedirs(backup_dir, exist_ok=True)
        fname = f'backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.db'
        dest  = os.path.join(backup_dir, fname)
        try:
            self.db.export_db(dest)
            self._refresh_backup_list(backup_dir)
            self.toast_cb(f'Respaldo guardado: {fname}')
        except Exception as e:
            self.toast_cb(f'Error al exportar: {e}')

    def _on_import_db(self, btn):
        dialog = Gtk.FileChooserDialog(
            title='Seleccionar respaldo',
            transient_for=self.get_root(),
            action=Gtk.FileChooserAction.OPEN
        )
        dialog.add_button('Cancelar', Gtk.ResponseType.CANCEL)
        dialog.add_button('Restaurar', Gtk.ResponseType.ACCEPT)

        db_filter = Gtk.FileFilter()
        db_filter.set_name('Base de datos SQLite')
        db_filter.add_pattern('*.db')
        dialog.add_filter(db_filter)

        dialog.connect('response', self._on_import_response)
        dialog.present()

    def _on_import_response(self, dialog, response_id):
        if response_id == Gtk.ResponseType.ACCEPT:
            src = dialog.get_file().get_path()
            dialog.destroy()
            confirm = Adw.MessageDialog(
                transient_for=self.get_root(),
                heading='Restaurar base de datos',
                body='Esto reemplazará TODOS tus datos actuales. ¿Continuar?'
            )
            confirm.add_response('cancel', 'Cancelar')
            confirm.add_response('restore', 'Restaurar')
            confirm.set_response_appearance('restore', Adw.ResponseAppearance.DESTRUCTIVE)

            def on_confirm(d, r):
                d.destroy()
                if r == 'restore':
                    try:
                        self.db.import_db(src)
                        self.toast_cb('Base de datos restaurada. Reinicia la aplicación.')
                    except Exception as e:
                        self.toast_cb(f'Error al restaurar: {e}')

            confirm.connect('response', on_confirm)
            confirm.present()
        else:
            dialog.destroy()

    # ==================================================================
    # PESTAÑA: HISTORIAL DE NOTIFICACIONES
    # ==================================================================
    def _tab_notification_log(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_top(12)
        box.set_margin_start(16)
        box.set_margin_end(16)
        box.set_margin_bottom(12)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        listbox = Gtk.ListBox()
        listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        listbox.add_css_class('boxed-list')
        scrolled.set_child(listbox)
        box.append(scrolled)

        logs = self.db.get_notification_log(100)
        if not logs:
            listbox.append(Adw.ActionRow(title='Sin notificaciones enviadas.'))
        else:
            for log in logs:
                status_icon = '✅' if log['status'] == 'Enviado' else '❌'
                row = Adw.ActionRow(
                    title=f"{status_icon} {log.get('debt_name','?')} → {log.get('email_to','?')}",
                    subtitle=f"{log['sent_at']}  {log.get('error_message','') or ''}"
                )
                listbox.append(row)

        return box
