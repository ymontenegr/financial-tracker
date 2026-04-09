#!/usr/bin/env python3
"""
Dashboard — Vista principal con KPIs, gráficos y resumen.
"""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, GLib

from datetime import datetime
from utils.helpers import (
    format_currency, format_date_display, month_name,
    days_until, urgency_label, hex_to_rgb
)

try:
    import matplotlib
    matplotlib.use('GTK4Agg')
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_gtk4agg import FigureCanvasGTK4Agg as FigureCanvas
    CHARTS_OK = True
except Exception:
    CHARTS_OK = False


class DashboardView(Gtk.Box):
    def __init__(self, db, toast_cb):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.db       = db
        self.toast_cb = toast_cb

        now = datetime.now()
        self._year  = now.year
        self._month = now.month

        self._build_filters()
        self._build_content()
        self.refresh()

    # ------------------------------------------------------------------
    # FILTROS
    # ------------------------------------------------------------------
    def _build_filters(self):
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        bar.set_margin_top(12)
        bar.set_margin_bottom(8)
        bar.set_margin_start(16)
        bar.set_margin_end(16)

        lbl = Gtk.Label(label='Período:')
        bar.append(lbl)

        self._month_combo = Gtk.ComboBoxText()
        months = ['Enero','Febrero','Marzo','Abril','Mayo','Junio',
                  'Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre']
        for i, m in enumerate(months, 1):
            self._month_combo.append(str(i), m)
        self._month_combo.set_active_id(str(self._month))
        self._month_combo.connect('changed', self._on_filter_changed)
        bar.append(self._month_combo)

        adj = Gtk.Adjustment(value=self._year, lower=2000, upper=2100, step_increment=1)
        self._year_spin = Gtk.SpinButton(adjustment=adj, climb_rate=1, digits=0)
        self._year_spin.set_numeric(True)
        self._year_spin.connect('value-changed', self._on_filter_changed)
        bar.append(self._year_spin)

        self.append(bar)

    def _on_filter_changed(self, widget):
        self._month = int(self._month_combo.get_active_id())
        self._year  = self._year_spin.get_value_as_int()
        self.refresh()

    # ------------------------------------------------------------------
    # CONTENIDO SCROLLABLE
    # ------------------------------------------------------------------
    def _build_content(self):
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.append(scrolled)

        self._content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self._content.set_margin_top(8)
        self._content.set_margin_bottom(16)
        self._content.set_margin_start(16)
        self._content.set_margin_end(16)
        scrolled.set_child(self._content)

    # ------------------------------------------------------------------
    # REFRESH
    # ------------------------------------------------------------------
    def refresh(self):
        # Limpiar contenido previo
        child = self._content.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._content.remove(child)
            child = nxt

        summary   = self.db.get_monthly_summary(self._year, self._month)
        currency  = self.db.get_setting('currency') or 'COP'
        symbol    = self.db.get_setting('currency_symbol') or '$'

        def fmt(v):
            return format_currency(v, symbol, currency)

        # KPI Cards
        self._content.append(self._build_kpi_row(summary, fmt))

        # Gráficos
        if CHARTS_OK:
            self._content.append(self._build_charts_row(symbol))
        else:
            notice = Gtk.Label(label='Instala matplotlib para ver gráficos: pip install matplotlib')
            notice.add_css_class('dim-label')
            self._content.append(notice)

        # Alertas de deudas próximas (7 días)
        upcoming = self.db.get_upcoming_debts(7)
        if upcoming:
            self._content.append(self._build_debt_alerts(upcoming, fmt))

        # Últimos 5 movimientos
        self._content.append(self._build_recent_transactions(fmt))

    # ------------------------------------------------------------------
    # KPI ROW
    # ------------------------------------------------------------------
    def _build_kpi_row(self, summary, fmt):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        row.set_homogeneous(True)

        # Balance color logic
        income = summary['income']
        balance = summary['balance']
        if balance > 0:
            if income > 0 and (balance / income) < 0.1:
                bal_class = 'kpi-warning'
            else:
                bal_class = 'kpi-positive'
        elif balance < 0:
            bal_class = 'kpi-negative'
        else:
            bal_class = 'kpi-neutral'

        cards = [
            ('💰 Ingresos',       fmt(summary['income']),        'kpi-positive'),
            ('💸 Gastos',         fmt(summary['expense']),       'kpi-negative'),
            ('⚖️ Balance',        fmt(summary['balance']),       bal_class),
            ('🗓️ Deudas Pendientes', fmt(summary['pending_debts']), 'kpi-warning'),
        ]
        for title, value, css in cards:
            row.append(self._kpi_card(title, value, css))
        return row

    def _kpi_card(self, title, value, css_class):
        frame = Gtk.Frame()
        frame.add_css_class('kpi-card')

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_margin_top(16)
        box.set_margin_bottom(16)
        box.set_margin_start(16)
        box.set_margin_end(16)

        title_lbl = Gtk.Label(label=title, xalign=0)
        title_lbl.add_css_class('kpi-title')
        box.append(title_lbl)

        val_lbl = Gtk.Label(label=value, xalign=0)
        val_lbl.add_css_class(css_class)
        box.append(val_lbl)

        frame.set_child(box)
        return frame

    # ------------------------------------------------------------------
    # GRÁFICOS
    # ------------------------------------------------------------------
    def _build_charts_row(self, symbol):
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)

        # Fila superior: Barras + Torta
        top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        top_row.set_homogeneous(True)

        bar_chart = self._chart_bar(symbol)
        pie_chart = self._chart_pie()

        top_row.append(bar_chart)
        top_row.append(pie_chart)
        outer.append(top_row)

        # Fila inferior: Línea de balance
        line_chart = self._chart_line(symbol)
        outer.append(line_chart)

        return outer

    def _chart_bar(self, symbol):
        """Ingresos vs Gastos por semana."""
        data = self.db.get_weekly_breakdown(self._year, self._month)

        fig = Figure(figsize=(6, 3.5), dpi=96, facecolor='none')
        ax  = fig.add_subplot(111)
        ax.set_facecolor('none')

        weeks   = [d['week'] for d in data]
        incomes = [d['income'] for d in data]
        expenses= [d['expense'] for d in data]

        if weeks:
            x = range(len(weeks))
            w = 0.35
            ax.bar([i - w/2 for i in x], incomes,  w, label='Ingresos', color='#2ECC71', alpha=0.85)
            ax.bar([i + w/2 for i in x], expenses, w, label='Gastos',   color='#E74C3C', alpha=0.85)
            ax.set_xticks(list(x))
            ax.set_xticklabels(weeks)
        else:
            ax.text(0.5, 0.5, 'Sin datos', ha='center', va='center', transform=ax.transAxes)

        ax.set_title(f'Ingresos vs Gastos — {month_name(self._month)} {self._year}', fontsize=10)
        ax.legend(fontsize=8)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
            lambda x, _: f'{symbol}{x:,.0f}'
        ))
        ax.tick_params(labelsize=8)
        fig.tight_layout(pad=1.0)

        canvas = FigureCanvas(fig)
        canvas.set_size_request(400, 250)
        return canvas

    def _chart_pie(self):
        """Distribución de gastos por categoría."""
        data = self.db.get_expense_by_category(self._year, self._month)

        fig = Figure(figsize=(5, 3.5), dpi=96, facecolor='none')
        ax  = fig.add_subplot(111)
        ax.set_facecolor('none')

        if data:
            labels = [d['name'] or 'Sin cat.' for d in data]
            values = [d['total'] for d in data]
            colors_list = [hex_to_rgb(d.get('color') or '#4F8EF7') for d in data]
            wedges, texts, autotexts = ax.pie(
                values, labels=None, colors=colors_list,
                autopct='%1.1f%%', startangle=90,
                pctdistance=0.75, wedgeprops=dict(width=0.6)
            )
            for at in autotexts:
                at.set_fontsize(7)
            ax.legend(wedges, labels, loc='lower center', fontsize=7,
                      bbox_to_anchor=(0.5, -0.15), ncol=3)
            ax.set_title('Gastos por Categoría', fontsize=10)
        else:
            ax.text(0.5, 0.5, 'Sin gastos', ha='center', va='center', transform=ax.transAxes)
            ax.set_title('Gastos por Categoría', fontsize=10)

        fig.tight_layout(pad=1.0)
        canvas = FigureCanvas(fig)
        canvas.set_size_request(350, 250)
        return canvas

    def _chart_line(self, symbol):
        """Evolución del balance durante el mes."""
        data = self.db.get_balance_evolution(self._year, self._month)

        fig = Figure(figsize=(12, 2.5), dpi=96, facecolor='none')
        ax  = fig.add_subplot(111)
        ax.set_facecolor('none')

        if data:
            dates   = [d['date'][8:10] + '/' + d['date'][5:7] for d in data]
            balances= [d['balance'] for d in data]
            ax.plot(dates, balances, 'o-', color='#4F8EF7', linewidth=2, markersize=4)
            ax.fill_between(range(len(balances)), 0, balances,
                            where=[b >= 0 for b in balances], alpha=0.15, color='#2ECC71')
            ax.fill_between(range(len(balances)), 0, balances,
                            where=[b < 0 for b in balances],  alpha=0.15, color='#E74C3C')
            ax.set_xticks(range(len(dates)))
            ax.set_xticklabels(dates, rotation=45, fontsize=7)
            ax.axhline(y=0, color='gray', linestyle='--', alpha=0.4)
            ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
                lambda x, _: f'{symbol}{x:,.0f}'
            ))
        else:
            ax.text(0.5, 0.5, 'Sin datos de balance', ha='center', va='center',
                    transform=ax.transAxes)

        ax.set_title('Evolución del Balance', fontsize=10)
        ax.tick_params(labelsize=8)
        fig.tight_layout(pad=1.0)

        canvas = FigureCanvas(fig)
        canvas.set_size_request(-1, 180)
        return canvas

    # ------------------------------------------------------------------
    # ALERTAS DE DEUDAS
    # ------------------------------------------------------------------
    def _build_debt_alerts(self, upcoming, fmt):
        group = Adw.PreferencesGroup(title=f'⚠️ Deudas Próximas ({len(upcoming)})')

        for d in upcoming:
            days = days_until(d['due_date'])
            emoji, _ = urgency_label(days)
            if days == 0:
                subtitle = f"{emoji} VENCE HOY — {fmt(d['amount'])}"
            elif days and days > 0:
                subtitle = f"{emoji} En {days} día(s) — {fmt(d['amount'])} — {d['due_date']}"
            else:
                subtitle = f"{emoji} VENCIDA — {fmt(d['amount'])} — {d['due_date']}"

            row = Adw.ActionRow(title=d['name'], subtitle=subtitle)
            group.add(row)

        return group

    # ------------------------------------------------------------------
    # ÚLTIMOS MOVIMIENTOS
    # ------------------------------------------------------------------
    def _build_recent_transactions(self, fmt):
        group = Adw.PreferencesGroup(title='Últimos 5 Movimientos')
        transactions = self.db.get_recent_transactions(5)

        if not transactions:
            group.add(Adw.ActionRow(title='Sin movimientos registrados'))
            return group

        for t in transactions:
            is_income = t['type'] == 'income'
            amount_str = ('+' if is_income else '-') + fmt(t['amount'])
            subtitle = f"{t['date']} · {t.get('category', '')} · {amount_str}"
            row = Adw.ActionRow(
                title=t.get('description') or '(Sin descripción)',
                subtitle=subtitle
            )
            color_lbl = Gtk.Label(label=amount_str)
            color_lbl.add_css_class('amount-income' if is_income else 'amount-expense')
            row.add_suffix(color_lbl)
            group.add(row)

        return group
