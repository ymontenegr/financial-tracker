#!/usr/bin/env python3
"""
Financial Tracker — Punto de entrada principal.
Shell con sidebar de navegación y stack de módulos.
"""

import sys
import os

# Asegurar que src/ está en el path para imports relativos
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, Gio, GLib

from db.database import Database
from modules.dashboard.view   import DashboardView
from modules.income.view      import IncomesView
from modules.expenses.view    import ExpensesView
from modules.debts.view       import DebtsView
from modules.reports.view     import ReportsView
from modules.settings.view    import SettingsView
from modules.notifications.notifier import Notifier
from modules.help.view import HelpView


NAV_ITEMS = [
    ('dashboard', 'go-home-symbolic',              'Dashboard'),
    ('income',    'list-add-symbolic',             'Ingresos'),
    ('expenses',  'tag-symbolic',                  'Gastos'),
    ('debts',     'alarm-symbolic',                'Deudas Futuras'),
    ('reports',   'x-office-spreadsheet-symbolic', 'Reportes'),
    ('help',      'help-browser-symbolic',         'Ayuda'),
    ('settings',  'preferences-system-symbolic',   'Configuración'),
]


class MainWindow(Adw.ApplicationWindow):
    def __init__(self, db: Database, **kwargs):
        super().__init__(**kwargs)
        self.db = db
        self.set_title('Financial Tracker')
        self.set_default_size(1280, 800)
        self.set_size_request(1024, 768)

        # Cargar CSS
        css_provider = Gtk.CssProvider()
        css_path = os.path.join(os.path.dirname(__file__), 'assets', 'styles', 'app.css')
        css_provider.load_from_path(css_path)
        Gtk.StyleContext.add_provider_for_display(
            self.get_display(),
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        # Toast overlay
        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.toast_overlay.set_child(root)

        # Header bar
        self.header = Adw.HeaderBar()
        self._build_header()
        root.append(self.header)

        # Contenido principal (sidebar + stack)
        body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        body.set_vexpand(True)
        root.append(body)

        # Sidebar
        sidebar = self._build_sidebar()
        body.append(sidebar)

        sep = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        body.append(sep)

        # Stack de módulos
        self.stack = Gtk.Stack()
        self.stack.set_hexpand(True)
        self.stack.set_vexpand(True)
        self.stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        body.append(self.stack)

        self._build_pages()
        self._apply_theme()

        # Notificaciones en background
        self.notifier = Notifier(self.db, toast_callback=self.show_toast)
        self.notifier.start()

        # Verificar gastos recurrentes al abrir
        GLib.idle_add(self._check_recurring_expenses)

    # ------------------------------------------------------------------
    # HEADER
    # ------------------------------------------------------------------
    def _build_header(self):
        self.title_label = Gtk.Label(label='Dashboard')
        self.title_label.add_css_class('title')
        self.header.set_title_widget(self.title_label)

        # Búsqueda
        self.search_button = Gtk.ToggleButton()
        self.search_button.set_icon_name('system-search-symbolic')
        self.search_button.set_tooltip_text('Buscar (Ctrl+F)')
        self.search_button.connect('toggled', self._on_search_toggled)
        self.header.pack_end(self.search_button)

        # Modo oscuro
        dark_button = Gtk.Button()
        dark_button.set_icon_name('weather-clear-night-symbolic')
        dark_button.set_tooltip_text('Alternar modo oscuro')
        dark_button.connect('clicked', self._on_toggle_theme)
        self.header.pack_end(dark_button)

    # ------------------------------------------------------------------
    # SIDEBAR
    # ------------------------------------------------------------------
    def _build_sidebar(self):
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        sidebar.set_size_request(220, -1)
        sidebar.add_css_class('sidebar')

        self.nav_list = Gtk.ListBox()
        self.nav_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.nav_list.add_css_class('sidebar-listbox')
        self.nav_list.set_vexpand(True)
        self.nav_list.connect('row-selected', self._on_nav_selected)
        sidebar.append(self.nav_list)

        for name, icon, label in NAV_ITEMS:
            row = self._nav_row(name, icon, label)
            self.nav_list.append(row)

        # Separador y botón Salir al fondo del sidebar
        sep = Gtk.Separator()
        sep.set_margin_top(4)
        sep.set_margin_bottom(4)
        sidebar.append(sep)

        quit_btn = Gtk.Button()
        quit_btn.add_css_class('flat')
        quit_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        quit_box.set_margin_top(8)
        quit_box.set_margin_bottom(12)
        quit_box.set_margin_start(16)
        quit_box.set_margin_end(16)
        quit_icon = Gtk.Image(icon_name='system-shutdown-symbolic')
        quit_lbl  = Gtk.Label(label='Salir', xalign=0)
        quit_lbl.set_hexpand(True)
        quit_lbl.add_css_class('nav-label')
        quit_box.append(quit_icon)
        quit_box.append(quit_lbl)
        quit_btn.set_child(quit_box)
        quit_btn.connect('clicked', lambda _: self.get_application().quit())
        sidebar.append(quit_btn)

        # Seleccionar Dashboard al inicio
        self.nav_list.select_row(self.nav_list.get_row_at_index(0))
        return sidebar

    def _nav_row(self, name, icon_name, label_text):
        row = Gtk.ListBoxRow()
        row.set_name(name)
        row.set_activatable(True)

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        box.set_margin_top(8)
        box.set_margin_bottom(8)
        box.set_margin_start(16)
        box.set_margin_end(16)

        icon = Gtk.Image(icon_name=icon_name)
        box.append(icon)

        lbl = Gtk.Label(label=label_text, xalign=0)
        lbl.set_hexpand(True)
        lbl.add_css_class('nav-label')
        box.append(lbl)

        row.set_child(box)
        return row

    def _on_nav_selected(self, listbox, row):
        if row is None or not hasattr(self, 'stack'):
            return
        name = row.get_name()
        self.stack.set_visible_child_name(name)
        # Actualizar título en header
        for n, _, label in NAV_ITEMS:
            if n == name:
                self.title_label.set_text(label)
                break
        # Refrescar la vista activa
        child = self.stack.get_visible_child()
        if hasattr(child, 'refresh'):
            child.refresh()

    # ------------------------------------------------------------------
    # MÓDULOS / STACK
    # ------------------------------------------------------------------
    def _build_pages(self):
        self.dashboard_view = DashboardView(db=self.db, toast_cb=self.show_toast)
        self.income_view    = IncomesView(db=self.db, toast_cb=self.show_toast, parent_win=self)
        self.expense_view   = ExpensesView(db=self.db, toast_cb=self.show_toast, parent_win=self)
        self.debts_view     = DebtsView(db=self.db, toast_cb=self.show_toast, parent_win=self,
                                        on_expense_added=self.expense_view.refresh)
        self.reports_view   = ReportsView(db=self.db, toast_cb=self.show_toast, parent_win=self)
        self.help_view      = HelpView(parent_win=self, db=self.db)
        self.settings_view  = SettingsView(db=self.db, toast_cb=self.show_toast,
                                           on_settings_changed=self._on_settings_changed)

        self.stack.add_named(self.dashboard_view, 'dashboard')
        self.stack.add_named(self.income_view,    'income')
        self.stack.add_named(self.expense_view,   'expenses')
        self.stack.add_named(self.debts_view,     'debts')
        self.stack.add_named(self.reports_view,   'reports')
        self.stack.add_named(self.help_view,      'help')
        self.stack.add_named(self.settings_view,  'settings')

    # ------------------------------------------------------------------
    # BÚSQUEDA GLOBAL
    # ------------------------------------------------------------------
    def _on_search_toggled(self, button):
        if button.get_active():
            self._show_search_bar()
        else:
            self._hide_search_bar()

    def _show_search_bar(self):
        if hasattr(self, '_search_bar'):
            return
        self._search_bar = Gtk.SearchBar()
        entry = Gtk.SearchEntry()
        entry.set_placeholder_text('Buscar en ingresos, gastos y deudas...')
        entry.set_hexpand(True)
        entry.connect('search-changed', self._on_search_changed)
        self._search_bar.set_child(entry)
        # Insertar debajo del header
        root = self.toast_overlay.get_child()
        root.prepend(self._search_bar)
        self._search_bar.set_search_mode(True)
        entry.grab_focus()

    def _hide_search_bar(self):
        if hasattr(self, '_search_bar'):
            root = self.toast_overlay.get_child()
            root.remove(self._search_bar)
            del self._search_bar

    def _on_search_changed(self, entry):
        query = entry.get_text().strip().lower()
        if not query:
            return
        # Navegar a cada módulo con búsqueda activa (sencillo: filtrar en vista activa)
        child = self.stack.get_visible_child()
        if hasattr(child, 'apply_search'):
            child.apply_search(query)

    # ------------------------------------------------------------------
    # TEMA
    # ------------------------------------------------------------------
    def _on_toggle_theme(self, button):
        sm = Adw.StyleManager.get_default()
        if sm.get_dark():
            sm.set_color_scheme(Adw.ColorScheme.FORCE_LIGHT)
            self.db.set_setting('theme', 'light')
        else:
            sm.set_color_scheme(Adw.ColorScheme.FORCE_DARK)
            self.db.set_setting('theme', 'dark')

    def _apply_theme(self):
        theme = self.db.get_setting('theme') or 'light'
        sm = Adw.StyleManager.get_default()
        if theme == 'dark':
            sm.set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        else:
            sm.set_color_scheme(Adw.ColorScheme.FORCE_LIGHT)

    def _on_settings_changed(self):
        self._apply_theme()
        self.dashboard_view.refresh()

    # ------------------------------------------------------------------
    # TOAST
    # ------------------------------------------------------------------
    def show_toast(self, message):
        toast = Adw.Toast(title=message)
        toast.set_timeout(3)
        self.toast_overlay.add_toast(toast)

    # ------------------------------------------------------------------
    # GASTOS RECURRENTES
    # ------------------------------------------------------------------
    def _check_recurring_expenses(self):
        from datetime import date
        today = date.today()
        if today.day != 1:
            return False  # Solo el día 1 de cada mes

        recurring = self.db.get_recurring_expenses()
        if not recurring:
            return False

        dialog = Adw.MessageDialog(
            transient_for=self,
            heading='Gastos Recurrentes',
            body=f'Hay {len(recurring)} gasto(s) recurrente(s). ¿Deseas registrarlos para este mes ({today.strftime("%B %Y")})?'
        )
        dialog.add_response('cancel', 'Omitir')
        dialog.add_response('register', 'Registrar')
        dialog.set_response_appearance('register', Adw.ResponseAppearance.SUGGESTED)
        dialog.connect('response', self._on_recurring_response, recurring)
        dialog.present()
        return False

    def _on_recurring_response(self, dialog, response_id, recurring):
        dialog.destroy()
        if response_id == 'register':
            from datetime import date
            today = date.today()
            count = 0
            for exp in recurring:
                self.db.add_expense(
                    category_id=exp['category_id'],
                    amount=exp['amount'],
                    description=f"[Recurrente] {exp['description']}",
                    date_str=today.isoformat(),
                    payment_method_id=exp['payment_method_id'],
                    is_recurring=True
                )
                count += 1
            self.show_toast(f'{count} gasto(s) recurrente(s) registrados.')
            self.expense_view.refresh()
            self.dashboard_view.refresh()


# ------------------------------------------------------------------
# APPLICATION
# ------------------------------------------------------------------
class FinancialTrackerApp(Adw.Application):
    def __init__(self):
        super().__init__(
            application_id='com.yovani.FinancialTracker',
            flags=Gio.ApplicationFlags.FLAGS_NONE
        )
        self.connect('activate', self._on_activate)
        self._setup_actions()

    def _on_activate(self, app):
        self.db = Database()
        win = MainWindow(db=self.db, application=app)
        win.set_icon_name('com.yovani.FinancialTracker')
        win.present()

    def _setup_actions(self):
        """Atajos de teclado globales."""
        shortcuts = {
            'new-income':  '<Control>i',
            'new-expense': '<Control>e',
            'new-debt':    '<Control>d',
            'go-home':     '<Control>h',
            'search':      '<Control>f',
            'export':      '<Control>p',
        }
        for name, accel in shortcuts.items():
            action = Gio.SimpleAction.new(name, None)
            action.connect('activate', self._on_shortcut, name)
            self.add_action(action)
            self.set_accels_for_action(f'app.{name}', [accel])

    def _on_shortcut(self, action, param, name):
        win = self.get_active_window()
        if not isinstance(win, MainWindow):
            return
        if name == 'go-home':
            win.nav_list.select_row(win.nav_list.get_row_at_index(0))
        elif name == 'new-income':
            win.nav_list.select_row(win.nav_list.get_row_at_index(1))
            if hasattr(win.income_view, 'open_add_dialog'):
                win.income_view.open_add_dialog()
        elif name == 'new-expense':
            win.nav_list.select_row(win.nav_list.get_row_at_index(2))
            if hasattr(win.expense_view, 'open_add_dialog'):
                win.expense_view.open_add_dialog()
        elif name == 'new-debt':
            win.nav_list.select_row(win.nav_list.get_row_at_index(3))
            if hasattr(win.debts_view, 'open_add_dialog'):
                win.debts_view.open_add_dialog()
        elif name == 'search':
            win.search_button.set_active(not win.search_button.get_active())
        elif name == 'export':
            win.nav_list.select_row(win.nav_list.get_row_at_index(4))


def main():
    app = FinancialTrackerApp()
    return app.run(sys.argv)


if __name__ == '__main__':
    main()
