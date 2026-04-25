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

    # ── Paleta y estilos compartidos ───────────────────────────────────
    _C_GREEN  = '#27AE60'
    _C_RED    = '#E74C3C'
    _C_BLUE   = '#4F8EF7'
    _C_GRAY   = '#BDC3C7'

    def _apply_chart_style(self, ax):
        """Estilo limpio y moderno para todos los gráficos."""
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color(self._C_GRAY)
        ax.spines['bottom'].set_color(self._C_GRAY)
        ax.tick_params(colors='#7F8C8D', labelsize=8)
        ax.yaxis.grid(True, color=self._C_GRAY, linestyle='--', linewidth=0.5, alpha=0.6)
        ax.set_axisbelow(True)

    def _chart_bar(self, symbol):
        """Ingresos vs Gastos por semana — barras modernas con etiquetas."""
        data     = self.db.get_weekly_breakdown(self._year, self._month)
        incomes  = [d['income']  for d in data]
        expenses = [d['expense'] for d in data]
        weeks    = [d['week']    for d in data]

        fig = Figure(figsize=(6, 3.5), dpi=96, facecolor='none')
        ax  = fig.add_subplot(111)
        ax.set_facecolor('none')
        self._apply_chart_style(ax)

        if any(v > 0 for v in incomes + expenses):
            x = list(range(len(weeks)))
            w = 0.38
            bars_i = ax.bar([i - w/2 for i in x], incomes,  w,
                            color=self._C_GREEN, alpha=0.88,
                            label='Ingresos', zorder=3)
            bars_e = ax.bar([i + w/2 for i in x], expenses, w,
                            color=self._C_RED,   alpha=0.88,
                            label='Gastos',   zorder=3)

            # Etiquetas de valor encima de cada barra
            for bar in bars_i:
                h = bar.get_height()
                if h > 0:
                    ax.text(bar.get_x() + bar.get_width()/2, h,
                            f'{symbol}{h:,.0f}',
                            ha='center', va='bottom', fontsize=6.5,
                            color=self._C_GREEN, fontweight='bold')
            for bar in bars_e:
                h = bar.get_height()
                if h > 0:
                    ax.text(bar.get_x() + bar.get_width()/2, h,
                            f'{symbol}{h:,.0f}',
                            ha='center', va='bottom', fontsize=6.5,
                            color=self._C_RED, fontweight='bold')

            ax.set_xticks(x)
            ax.set_xticklabels(weeks)
            ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
                lambda v, _: f'{symbol}{v:,.0f}'
            ))
            leg = ax.legend(fontsize=8, framealpha=0, loc='upper left')
            for text in leg.get_texts():
                text.set_color('#7F8C8D')
        else:
            ax.text(0.5, 0.5, 'Sin datos en este período',
                    ha='center', va='center', transform=ax.transAxes,
                    color='#95A5A6', fontsize=10)

        ax.set_title(f'Ingresos vs Gastos — {month_name(self._month)} {self._year}',
                     fontsize=10, fontweight='bold', color='#2C3E50', pad=10)
        fig.tight_layout(pad=1.2)
        canvas = FigureCanvas(fig)
        canvas.set_size_request(400, 260)
        return canvas

    def _chart_pie(self):
        """Donut moderno: total en el centro, leyenda lateral."""
        data = self.db.get_expense_by_category(self._year, self._month)

        fig = Figure(figsize=(5.5, 3.5), dpi=96, facecolor='none')
        ax  = fig.add_axes([0, 0, 0.6, 1])   # donut ocupa 60% izquierdo
        ax.set_facecolor('none')

        if data:
            labels      = [d['name'] or 'Sin cat.' for d in data]
            values      = [d['total'] for d in data]
            total       = sum(values)
            colors_list = [hex_to_rgb(d.get('color') or self._C_BLUE) for d in data]

            wedges, _ = ax.pie(
                values,
                colors=colors_list,
                startangle=90,
                wedgeprops=dict(width=0.55, edgecolor='white', linewidth=1.5),
                counterclock=False,
            )

            # Texto central: total
            ax.text(0, 0.10, 'Total',  ha='center', va='center',
                    fontsize=8, color='#7F8C8D')
            currency = self.db.get_setting('currency') or 'COP'
            symbol   = self.db.get_setting('currency_symbol') or '$'
            from utils.helpers import format_currency
            ax.text(0, -0.12, format_currency(total, symbol, currency),
                    ha='center', va='center',
                    fontsize=9, fontweight='bold', color='#2C3E50')

            # Leyenda lateral derecha
            legend_ax = fig.add_axes([0.58, 0.05, 0.42, 0.90])
            legend_ax.set_facecolor('none')
            legend_ax.axis('off')
            pcts = [v / total * 100 for v in values]
            for idx, (label, pct, color) in enumerate(zip(labels, pcts, colors_list)):
                y = 0.95 - idx * (0.90 / max(len(labels), 1))
                legend_ax.add_patch(matplotlib.patches.FancyBboxPatch(
                    (0, y - 0.025), 0.12, 0.05,
                    boxstyle='round,pad=0.01', color=color, transform=legend_ax.transAxes
                ))
                name = label if len(label) <= 14 else label[:13] + '…'
                legend_ax.text(0.17, y, f'{name}  {pct:.1f}%',
                               va='center', fontsize=7.5, color='#2C3E50',
                               transform=legend_ax.transAxes)

            ax.set_title('Gastos por Categoría', fontsize=10,
                         fontweight='bold', color='#2C3E50', pad=8)
        else:
            ax.text(0.5, 0.5, 'Sin gastos registrados',
                    ha='center', va='center', transform=ax.transAxes,
                    color='#95A5A6', fontsize=10)
            ax.set_title('Gastos por Categoría', fontsize=10,
                         fontweight='bold', color='#2C3E50', pad=8)

        canvas = FigureCanvas(fig)
        canvas.set_size_request(380, 260)
        return canvas

    def _chart_line(self, symbol):
        """Balance diario con línea suavizada, relleno degradado y anotación del último valor."""
        data = self.db.get_balance_evolution(self._year, self._month)

        fig = Figure(figsize=(12, 2.8), dpi=96, facecolor='none')
        ax  = fig.add_subplot(111)
        ax.set_facecolor('none')
        self._apply_chart_style(ax)

        if data and len(data) >= 1:
            dates    = [d['date'][8:10] + '/' + d['date'][5:7] for d in data]
            balances = [d['balance'] for d in data]
            x_idx    = list(range(len(balances)))

            # Línea suavizada con numpy si hay ≥ 4 puntos
            if len(balances) >= 4:
                import numpy as np
                xnew  = np.linspace(0, len(balances) - 1, 300)
                coefs = np.polyfit(x_idx, balances, min(3, len(balances) - 1))
                ynew  = np.polyval(coefs, xnew)
                ax.plot(xnew, ynew, color=self._C_BLUE, linewidth=2.2, zorder=3)
                ax.fill_between(xnew, 0, ynew,
                                where=ynew >= 0, alpha=0.18, color=self._C_GREEN, zorder=2)
                ax.fill_between(xnew, 0, ynew,
                                where=ynew < 0,  alpha=0.18, color=self._C_RED,   zorder=2)
            else:
                ax.plot(x_idx, balances, color=self._C_BLUE, linewidth=2.2, zorder=3)
                ax.fill_between(x_idx, 0, balances,
                                where=[b >= 0 for b in balances],
                                alpha=0.18, color=self._C_GREEN, zorder=2)
                ax.fill_between(x_idx, 0, balances,
                                where=[b < 0 for b in balances],
                                alpha=0.18, color=self._C_RED,   zorder=2)

            # Puntos reales encima
            ax.scatter(x_idx, balances, color=self._C_BLUE,
                       s=30, zorder=4, edgecolors='white', linewidths=1)

            # Anotación del último valor
            last_x, last_y = x_idx[-1], balances[-1]
            color_ann = self._C_GREEN if last_y >= 0 else self._C_RED
            ax.annotate(
                f'{symbol}{last_y:,.0f}',
                xy=(last_x, last_y),
                xytext=(last_x - 0.5, last_y + (max(balances) - min(balances)) * 0.12 + 1),
                fontsize=8, fontweight='bold', color=color_ann,
                arrowprops=dict(arrowstyle='->', color=color_ann, lw=1.2)
            )

            ax.axhline(y=0, color='#95A5A6', linestyle='--', linewidth=1, alpha=0.7)
            step = max(1, len(dates) // 8)
            shown_idx   = list(range(0, len(dates), step))
            shown_labels = [dates[i] for i in shown_idx]
            ax.set_xticks(shown_idx)
            ax.set_xticklabels(shown_labels, rotation=30, fontsize=7.5)
            ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
                lambda v, _: f'{symbol}{v:,.0f}'
            ))
        else:
            ax.text(0.5, 0.5, 'Sin datos de balance en este período',
                    ha='center', va='center', transform=ax.transAxes,
                    color='#95A5A6', fontsize=10)

        ax.set_title('Evolución del Balance', fontsize=10,
                     fontweight='bold', color='#2C3E50', pad=8)
        fig.tight_layout(pad=1.2)
        canvas = FigureCanvas(fig)
        canvas.set_size_request(-1, 200)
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
