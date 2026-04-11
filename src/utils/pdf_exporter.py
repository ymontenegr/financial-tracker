#!/usr/bin/env python3
"""Generación de reportes PDF con ReportLab."""

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Table, TableStyle,
    Spacer, HRFlowable
)
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from datetime import datetime

PAGE_W, PAGE_H = A4
MARGIN = 2 * cm
USABLE_W = PAGE_W - 2 * MARGIN   # ~17 cm

BLUE   = colors.HexColor('#4F8EF7')
GREEN  = colors.HexColor('#2ECC71')
RED    = colors.HexColor('#E74C3C')
YELLOW = colors.HexColor('#F39C12')
GRAY   = colors.HexColor('#6C757D')
LIGHT  = colors.HexColor('#F8F9FA')


def _base_doc(filepath, title):
    return SimpleDocTemplate(
        filepath,
        pagesize=A4,
        rightMargin=MARGIN, leftMargin=MARGIN,
        topMargin=2*cm, bottomMargin=2*cm,
        title=title,
        author='Financial Tracker',
    )


def _styles():
    s = getSampleStyleSheet()
    s.add(ParagraphStyle('AppTitle',  fontSize=18, textColor=BLUE, spaceAfter=4, alignment=TA_CENTER))
    s.add(ParagraphStyle('Section',   fontSize=12, textColor=BLUE, spaceBefore=12, spaceAfter=4, fontName='Helvetica-Bold'))
    s.add(ParagraphStyle('Footer',    fontSize=8,  textColor=GRAY, alignment=TA_CENTER))
    s.add(ParagraphStyle('RightBold', fontSize=10, fontName='Helvetica-Bold', alignment=TA_RIGHT))
    s.add(ParagraphStyle('Cell',      fontSize=9,  leading=12))
    s.add(ParagraphStyle('CellRight', fontSize=9,  leading=12, alignment=TA_RIGHT))
    s.add(ParagraphStyle('CellHdr',   fontSize=10, leading=13, fontName='Helvetica-Bold',
                         textColor=colors.white))
    return s


def _p(text, style):
    """Wrap text in a Paragraph so ReportLab handles line breaks."""
    return Paragraph(str(text) if text is not None else '', style)


def _header_footer(canvas, doc, title, user_name):
    canvas.saveState()
    canvas.setFont('Helvetica-Bold', 14)
    canvas.setFillColor(BLUE)
    canvas.drawString(MARGIN, PAGE_H - 1.5*cm, 'Financial Tracker')
    canvas.setFont('Helvetica', 9)
    canvas.setFillColor(GRAY)
    canvas.drawRightString(PAGE_W - MARGIN, PAGE_H - 1.5*cm, title)
    canvas.setFont('Helvetica', 8)
    canvas.drawString(MARGIN, 1*cm, f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}  |  {user_name}')
    canvas.drawRightString(PAGE_W - MARGIN, 1*cm, f'Página {doc.page}')
    canvas.restoreState()


def _table_style(has_header=True):
    base = [
        ('FONTNAME',        (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE',        (0, 0), (-1, -1), 9),
        ('GRID',            (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ('ROWBACKGROUNDS',  (0, 1), (-1, -1), [colors.white, LIGHT]),
        ('VALIGN',          (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING',     (0, 0), (-1, -1), 6),
        ('RIGHTPADDING',    (0, 0), (-1, -1), 6),
        ('TOPPADDING',      (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING',   (0, 0), (-1, -1), 5),
    ]
    if has_header:
        base += [
            ('BACKGROUND',  (0, 0), (-1, 0), BLUE),
            ('TEXTCOLOR',   (0, 0), (-1, 0), colors.white),
            ('FONTNAME',    (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE',    (0, 0), (-1, 0), 10),
        ]
    return TableStyle(base)


# ------------------------------------------------------------------
# R1 — Reporte Mensual
# ------------------------------------------------------------------
def export_monthly_report(filepath, data, year, month, user_name, currency_symbol, month_name):
    doc   = _base_doc(filepath, f'Reporte Mensual — {month_name} {year}')
    s     = _styles()
    story = []

    story.append(Paragraph('Financial Tracker', s['AppTitle']))
    story.append(Paragraph(f'Reporte Mensual — {month_name} {year}', s['Section']))
    story.append(HRFlowable(width='100%', color=BLUE, spaceAfter=8))

    # KPI summary
    summary = data['summary']
    kpi_data = [
        [_p('Ingresos', s['Cell']), _p(f"{currency_symbol}{summary['income']:,.0f}", s['CellRight'])],
        [_p('Gastos',   s['Cell']), _p(f"{currency_symbol}{summary['expense']:,.0f}", s['CellRight'])],
        [_p('Balance',  s['Cell']), _p(f"{currency_symbol}{summary['balance']:,.0f}", s['CellRight'])],
    ]
    kpi_table = Table(kpi_data, colWidths=[USABLE_W * 0.6, USABLE_W * 0.4])
    kpi_table.setStyle(_table_style(has_header=False))
    story.append(kpi_table)
    story.append(Spacer(1, 0.5*cm))

    # Columnas: Fecha | Tipo | Descripción | Método | Monto
    # Anchos:   2.2   | 3.2  | 4.8         | 4.0    | 2.8  = 17 cm
    col_5 = [2.2*cm, 3.2*cm, 4.8*cm, 4.0*cm, 2.8*cm]

    # Ingresos
    story.append(Paragraph('Ingresos', s['Section']))
    if data['incomes']:
        rows = [[
            _p('Fecha',       s['CellHdr']),
            _p('Tipo',        s['CellHdr']),
            _p('Descripción', s['CellHdr']),
            _p('Método',      s['CellHdr']),
            _p('Monto',       s['CellHdr']),
        ]]
        for r in data['incomes']:
            rows.append([
                _p(r.get('date', ''),        s['Cell']),
                _p(r.get('type_name', ''),   s['Cell']),
                _p(r.get('description', ''), s['Cell']),
                _p(r.get('method_name', ''), s['Cell']),
                _p(f"{currency_symbol}{r['amount']:,.0f}", s['CellRight']),
            ])
        t = Table(rows, colWidths=col_5)
        t.setStyle(_table_style())
        story.append(t)
    else:
        story.append(Paragraph('Sin registros.', s['Normal']))

    story.append(Spacer(1, 0.5*cm))

    # Gastos
    story.append(Paragraph('Gastos', s['Section']))
    if data['expenses']:
        rows = [[
            _p('Fecha',       s['CellHdr']),
            _p('Categoría',   s['CellHdr']),
            _p('Descripción', s['CellHdr']),
            _p('Método',      s['CellHdr']),
            _p('Monto',       s['CellHdr']),
        ]]
        for r in data['expenses']:
            rows.append([
                _p(r.get('date', ''),            s['Cell']),
                _p(r.get('category_name', ''),   s['Cell']),
                _p(r.get('description', ''),     s['Cell']),
                _p(r.get('method_name', ''),     s['Cell']),
                _p(f"{currency_symbol}{r['amount']:,.0f}", s['CellRight']),
            ])
        t = Table(rows, colWidths=col_5)
        t.setStyle(_table_style())
        story.append(t)
    else:
        story.append(Paragraph('Sin registros.', s['Normal']))

    from functools import partial
    title = f'Reporte Mensual — {month_name} {year}'
    doc.build(story, onFirstPage=partial(_header_footer, title=title, user_name=user_name),
              onLaterPages=partial(_header_footer, title=title, user_name=user_name))


# ------------------------------------------------------------------
# R2 — Reporte Anual
# ------------------------------------------------------------------
def export_annual_report(filepath, data, year, user_name, currency_symbol, month_names):
    from functools import partial
    doc   = _base_doc(filepath, f'Reporte Anual {year}')
    s     = _styles()
    story = []

    story.append(Paragraph('Financial Tracker', s['AppTitle']))
    story.append(Paragraph(f'Reporte Anual — {year}', s['Section']))
    story.append(HRFlowable(width='100%', color=BLUE, spaceAfter=8))

    col_4 = [USABLE_W / 4] * 4

    rows = [[
        _p('Mes',      s['CellHdr']),
        _p('Ingresos', s['CellHdr']),
        _p('Gastos',   s['CellHdr']),
        _p('Balance',  s['CellHdr']),
    ]]
    for r in data:
        rows.append([
            _p(month_names[r['month']],                       s['Cell']),
            _p(f"{currency_symbol}{r['income']:,.0f}",        s['CellRight']),
            _p(f"{currency_symbol}{r['expense']:,.0f}",       s['CellRight']),
            _p(f"{currency_symbol}{r['balance']:,.0f}",       s['CellRight']),
        ])
    total_income  = sum(r['income']  for r in data)
    total_expense = sum(r['expense'] for r in data)
    rows.append([
        _p('TOTAL', s['Cell']),
        _p(f"{currency_symbol}{total_income:,.0f}",                     s['CellRight']),
        _p(f"{currency_symbol}{total_expense:,.0f}",                    s['CellRight']),
        _p(f"{currency_symbol}{total_income - total_expense:,.0f}",     s['CellRight']),
    ])

    t = Table(rows, colWidths=col_4)
    style = _table_style()
    style.add('FONTNAME',   (0, -1), (-1, -1), 'Helvetica-Bold')
    style.add('BACKGROUND', (0, -1), (-1, -1), LIGHT)
    t.setStyle(style)
    story.append(t)

    title = f'Reporte Anual {year}'
    doc.build(story, onFirstPage=partial(_header_footer, title=title, user_name=user_name),
              onLaterPages=partial(_header_footer, title=title, user_name=user_name))


# ------------------------------------------------------------------
# R3 — Reporte por Categoría
# ------------------------------------------------------------------
def export_category_report(filepath, rows, category_name, user_name, currency_symbol):
    from functools import partial
    title = f'Gastos — {category_name}'
    doc   = _base_doc(filepath, title)
    s     = _styles()
    story = []

    story.append(Paragraph('Financial Tracker', s['AppTitle']))
    story.append(Paragraph(title, s['Section']))
    story.append(HRFlowable(width='100%', color=BLUE, spaceAfter=8))

    # Columnas: Fecha | Descripción | Método | Recurrente | Monto
    # Anchos:   2.2   | 6.5         | 4.0    | 2.0        | 2.3  = 17 cm
    col_cat = [2.2*cm, 6.5*cm, 4.0*cm, 2.0*cm, 2.3*cm]

    if rows:
        total = sum(r['amount'] for r in rows)
        table_rows = [[
            _p('Fecha',       s['CellHdr']),
            _p('Descripción', s['CellHdr']),
            _p('Método',      s['CellHdr']),
            _p('Recurrente',  s['CellHdr']),
            _p('Monto',       s['CellHdr']),
        ]]
        for r in rows:
            table_rows.append([
                _p(r.get('date', ''),                          s['Cell']),
                _p(r.get('description', ''),                   s['Cell']),
                _p(r.get('method_name', ''),                   s['Cell']),
                _p('Sí' if r.get('is_recurring') else 'No',   s['Cell']),
                _p(f"{currency_symbol}{r['amount']:,.0f}",     s['CellRight']),
            ])
        table_rows.append([
            _p('', s['Cell']), _p('', s['Cell']), _p('', s['Cell']),
            _p('TOTAL', s['Cell']),
            _p(f"{currency_symbol}{total:,.0f}", s['CellRight']),
        ])
        t = Table(table_rows, colWidths=col_cat)
        style = _table_style()
        style.add('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold')
        t.setStyle(style)
        story.append(t)
    else:
        story.append(Paragraph('Sin registros.', s['Normal']))

    doc.build(story, onFirstPage=partial(_header_footer, title=title, user_name=user_name),
              onLaterPages=partial(_header_footer, title=title, user_name=user_name))


# ------------------------------------------------------------------
# R4 — Reporte de Deudas
# ------------------------------------------------------------------
def export_debt_report(filepath, rows, user_name, currency_symbol):
    from functools import partial
    title = 'Reporte de Deudas'
    doc   = _base_doc(filepath, title)
    s     = _styles()
    story = []

    story.append(Paragraph('Financial Tracker', s['AppTitle']))
    story.append(Paragraph(title, s['Section']))
    story.append(HRFlowable(width='100%', color=BLUE, spaceAfter=8))

    # Columnas: Nombre | Categoría | Monto | Vencimiento | Estado
    # Anchos:   4.5    | 3.5       | 3.0   | 2.8         | 3.2   = 17 cm
    col_debt = [4.5*cm, 3.5*cm, 3.0*cm, 2.8*cm, 3.2*cm]

    if rows:
        table_rows = [[
            _p('Nombre',       s['CellHdr']),
            _p('Categoría',    s['CellHdr']),
            _p('Monto',        s['CellHdr']),
            _p('Vencimiento',  s['CellHdr']),
            _p('Estado',       s['CellHdr']),
        ]]
        for r in rows:
            table_rows.append([
                _p(r.get('name', ''),        s['Cell']),
                _p(r.get('category_name', ''), s['Cell']),
                _p(f"{currency_symbol}{r['amount']:,.0f}", s['CellRight']),
                _p(r.get('due_date', ''),    s['Cell']),
                _p(r.get('status_name', ''), s['Cell']),
            ])
        t = Table(table_rows, colWidths=col_debt)
        t.setStyle(_table_style())
        story.append(t)
    else:
        story.append(Paragraph('Sin registros.', s['Normal']))

    doc.build(story, onFirstPage=partial(_header_footer, title=title, user_name=user_name),
              onLaterPages=partial(_header_footer, title=title, user_name=user_name))


# ------------------------------------------------------------------
# R5 — Reporte Balance Acumulado
# ------------------------------------------------------------------
def export_balance_report(filepath, rows, user_name, currency_symbol, month_names):
    from functools import partial
    title = 'Balance Acumulado'
    doc   = _base_doc(filepath, title)
    s     = _styles()
    story = []

    story.append(Paragraph('Financial Tracker', s['AppTitle']))
    story.append(Paragraph(title, s['Section']))
    story.append(HRFlowable(width='100%', color=BLUE, spaceAfter=8))

    # Columnas: Período | Ingresos | Gastos | Balance Mes | Acumulado
    # Anchos:   3.4     | 3.4      | 3.4    | 3.4         | 3.4  = 17 cm
    col_bal = [USABLE_W / 5] * 5

    if rows:
        table_rows = [[
            _p('Período',     s['CellHdr']),
            _p('Ingresos',    s['CellHdr']),
            _p('Gastos',      s['CellHdr']),
            _p('Balance Mes', s['CellHdr']),
            _p('Acumulado',   s['CellHdr']),
        ]]
        cumulative = 0
        for r in rows:
            cumulative += r['balance']
            table_rows.append([
                _p(f"{month_names[r['month']]} {r['year']}",  s['Cell']),
                _p(f"{currency_symbol}{r['income']:,.0f}",    s['CellRight']),
                _p(f"{currency_symbol}{r['expense']:,.0f}",   s['CellRight']),
                _p(f"{currency_symbol}{r['balance']:,.0f}",   s['CellRight']),
                _p(f"{currency_symbol}{cumulative:,.0f}",     s['CellRight']),
            ])
        t = Table(table_rows, colWidths=col_bal)
        t.setStyle(_table_style())
        story.append(t)

    doc.build(story, onFirstPage=partial(_header_footer, title=title, user_name=user_name),
              onLaterPages=partial(_header_footer, title=title, user_name=user_name))


# ------------------------------------------------------------------
# R6 — Reporte de Auditoría
# ------------------------------------------------------------------
def export_audit_report(filepath, rows, user_name, month_name, year):
    from functools import partial
    title = f'Auditoría — {month_name} {year}'
    doc   = _base_doc(filepath, title)
    s     = _styles()
    story = []

    story.append(Paragraph('Financial Tracker', s['AppTitle']))
    story.append(Paragraph(title, s['Section']))
    story.append(HRFlowable(width='100%', color=BLUE, spaceAfter=8))

    if rows:
        story.append(Paragraph(f'Total de registros: {len(rows)}', s['Normal']))
        story.append(Spacer(1, 0.3*cm))

        # Anchos: Fecha/Hora | Tabla | ID | Acción | Campo | Usuario | Val.Ant | Val.Nuevo
        # Total = 17 cm
        col_audit = [3.2*cm, 2.8*cm, 1.0*cm, 1.8*cm, 2.2*cm, 2.2*cm, 1.9*cm, 1.9*cm]

        table_rows = [[
            _p('Fecha/Hora',     s['CellHdr']),
            _p('Tabla',         s['CellHdr']),
            _p('ID',            s['CellHdr']),
            _p('Acción',        s['CellHdr']),
            _p('Campo',         s['CellHdr']),
            _p('Usuario',       s['CellHdr']),
            _p('Valor anterior',s['CellHdr']),
            _p('Valor nuevo',   s['CellHdr']),
        ]]

        # Estilos de acción por color
        action_colors = {
            'INSERT': colors.HexColor('#D5F5E3'),
            'UPDATE': colors.HexColor('#FEF9E7'),
            'DELETE': colors.HexColor('#FADBD8'),
        }

        row_styles = []
        for i, r in enumerate(rows, 1):
            action = r.get('action', '')
            table_rows.append([
                _p(str(r.get('changed_at', ''))[:19], s['Cell']),
                _p(r.get('table_name', ''),            s['Cell']),
                _p(str(r.get('record_id', '')),        s['Cell']),
                _p(action,                              s['Cell']),
                _p(r.get('field_name', '') or '',       s['Cell']),
                _p(r.get('user_name',  '') or '',       s['Cell']),
                _p(str(r.get('old_value', '') or ''),  s['Cell']),
                _p(str(r.get('new_value', '') or ''),  s['Cell']),
            ])
            if action in action_colors:
                row_styles.append(
                    ('BACKGROUND', (0, i), (-1, i), action_colors[action])
                )

        t = Table(table_rows, colWidths=col_audit, repeatRows=1)
        style = _table_style()
        for rs in row_styles:
            style.add(*rs)
        t.setStyle(style)
        story.append(t)

        # Leyenda
        story.append(Spacer(1, 0.4*cm))
        legend_data = [[
            _p('■ INSERT — Nuevo registro', s['Cell']),
            _p('■ UPDATE — Modificación', s['Cell']),
            _p('■ DELETE — Eliminación', s['Cell']),
        ]]
        legend = Table(legend_data, colWidths=[USABLE_W / 3] * 3)
        legend.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, 0), action_colors['INSERT']),
            ('BACKGROUND', (1, 0), (1, 0), action_colors['UPDATE']),
            ('BACKGROUND', (2, 0), (2, 0), action_colors['DELETE']),
            ('FONTSIZE',   (0, 0), (-1, -1), 8),
            ('GRID',       (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ('LEFTPADDING',(0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING',(0, 0),(-1,-1),4),
        ]))
        story.append(legend)
    else:
        story.append(Paragraph('Sin registros de auditoría para el período seleccionado.',
                               s['Normal']))

    doc.build(story,
              onFirstPage=partial(_header_footer, title=title, user_name=user_name),
              onLaterPages=partial(_header_footer, title=title, user_name=user_name))


# ------------------------------------------------------------------
# CSV genérico
# ------------------------------------------------------------------
def export_csv(filepath, rows, fields):
    import csv
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)
