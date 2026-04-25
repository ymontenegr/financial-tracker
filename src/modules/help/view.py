#!/usr/bin/env python3
"""Módulo de Ayuda — atajos de teclado y diálogo Acerca de."""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, GLib
import os

APP_VERSION   = 'v1.2.2'
APP_DATE      = 'Abril 2026'
AUTHOR_NAME   = 'Yovani Montenegro Martínez'
AUTHOR_EMAIL  = 'hixiony@gmail.com'
GITHUB_URL    = 'https://github.com/ymontenegr/financial-tracker'

SHORTCUTS = [
    ('Ctrl + H', 'Ir al Dashboard'),
    ('Ctrl + I', 'Registrar nuevo ingreso'),
    ('Ctrl + E', 'Registrar nuevo gasto'),
    ('Ctrl + D', 'Registrar nueva deuda'),
    ('Ctrl + P', 'Ir a Reportes'),
    ('Ctrl + F', 'Búsqueda global en la vista activa'),
]


class HelpView(Gtk.Box):
    def __init__(self, parent_win, db):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.parent_win = parent_win
        self.db = db
        self._build()

    def refresh(self):
        pass

    def _build(self):
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.append(scrolled)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24)
        content.set_margin_top(24)
        content.set_margin_bottom(24)
        content.set_margin_start(40)
        content.set_margin_end(40)
        scrolled.set_child(content)

        # ── Título de sección ──────────────────────────────────────────
        header = Gtk.Label(label='Atajos de Teclado', xalign=0)
        header.add_css_class('section-title')
        content.append(header)

        subtitle = Gtk.Label(
            label='Accede rápidamente a las funciones principales con estos atajos:',
            xalign=0
        )
        subtitle.add_css_class('dim-label')
        subtitle.set_margin_bottom(4)
        content.append(subtitle)

        # ── Tabla de atajos ────────────────────────────────────────────
        shortcuts_group = Adw.PreferencesGroup()
        for keys, desc in SHORTCUTS:
            row = Adw.ActionRow(title=desc)
            badge = Gtk.Label(label=keys)
            badge.add_css_class('monospace')
            badge.set_valign(Gtk.Align.CENTER)
            badge.set_margin_start(8)

            # Pastilla de fondo para el atajo
            frame = Gtk.Frame()
            frame.set_child(badge)
            frame.add_css_class('shortcut-badge')
            badge.set_margin_top(6)
            badge.set_margin_bottom(6)
            badge.set_margin_start(12)
            badge.set_margin_end(12)

            row.add_suffix(frame)
            shortcuts_group.add(row)

        content.append(shortcuts_group)

        # ── Separador ──────────────────────────────────────────────────
        content.append(Gtk.Separator())

        # ── Botón Acerca de ────────────────────────────────────────────
        about_btn = Gtk.Button()
        about_btn.add_css_class('suggested-action')
        about_btn.set_halign(Gtk.Align.START)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_box.set_margin_top(6)
        btn_box.set_margin_bottom(6)
        btn_box.set_margin_start(12)
        btn_box.set_margin_end(12)
        btn_box.append(Gtk.Image(icon_name='help-about-symbolic'))
        btn_box.append(Gtk.Label(label='Acerca de Financial Tracker'))
        about_btn.set_child(btn_box)
        about_btn.connect('clicked', self._show_about)
        content.append(about_btn)

    def _show_about(self, _):
        dialog = Adw.MessageDialog(
            transient_for=self.parent_win,
            heading='Financial Tracker',
        )

        # Contenido del diálogo
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        box.set_margin_top(8)
        box.set_margin_bottom(8)
        box.set_margin_start(8)
        box.set_margin_end(8)

        # Ícono de la app
        icon_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            '..', '..', 'assets', 'icons', 'app_icon_128.png'
        )
        if os.path.exists(icon_path):
            from gi.repository import GdkPixbuf
            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_size(icon_path, 96, 96)
            from gi.repository import Gdk
            texture = Gdk.Texture.new_for_pixbuf(pixbuf)
            icon_img = Gtk.Image.new_from_paintable(texture)
            icon_img.set_pixel_size(96)
            icon_img.set_halign(Gtk.Align.CENTER)
            box.append(icon_img)

        def _info_row(label, value, is_link=False):
            row_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            row_box.set_halign(Gtk.Align.CENTER)
            lbl = Gtk.Label()
            lbl.set_markup(f'<b>{label}</b>')
            row_box.append(lbl)
            if is_link:
                val_lbl = Gtk.LinkButton(uri=value, label=value)
            else:
                val_lbl = Gtk.Label(label=value)
            row_box.append(val_lbl)
            return row_box

        ver_lbl = Gtk.Label()
        ver_lbl.set_markup(f'<span size="large" weight="bold">{APP_VERSION}</span>')
        ver_lbl.set_halign(Gtk.Align.CENTER)
        box.append(ver_lbl)

        desc = Gtk.Label(
            label='Aplicación de escritorio para el control personal de finanzas.'
        )
        desc.set_halign(Gtk.Align.CENTER)
        desc.add_css_class('dim-label')
        desc.set_wrap(True)
        box.append(desc)

        box.append(Gtk.Separator())

        box.append(_info_row('Creador:', AUTHOR_NAME))
        box.append(_info_row('Correo:', AUTHOR_EMAIL))
        box.append(_info_row('Versión:', APP_VERSION))
        box.append(_info_row('Fecha:', APP_DATE))
        box.append(_info_row('Repositorio:', GITHUB_URL, is_link=True))

        box.append(Gtk.Separator())

        tech_lbl = Gtk.Label()
        tech_lbl.set_markup('<small>Python · GTK4 · Libadwaita · SQLite · Matplotlib · ReportLab</small>')
        tech_lbl.set_halign(Gtk.Align.CENTER)
        tech_lbl.add_css_class('dim-label')
        box.append(tech_lbl)

        dialog.set_extra_child(box)
        dialog.add_response('close', 'Cerrar')
        dialog.set_default_response('close')
        dialog.connect('response', lambda d, _: GLib.idle_add(d.destroy))
        dialog.present()
