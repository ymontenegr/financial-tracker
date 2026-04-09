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
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from datetime import datetime

PAGE_W, PAGE_H = A4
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
        rightMargin=2*cm, leftMargin=2*cm,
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
    return s


def _header_footer(canvas, doc, title, user_name):
    canvas.saveState()
    canvas.setFont('Helvetica-Bold', 14)
    canvas.setFillColor(BLUE)
    canvas.drawString(2*cm, PAGE_H - 1.5*cm, 'Financial Tracker')
    canvas.setFont('Helvetica', 9)
    canvas.setFillColor(GRAY)
    canvas.drawRightString(PAGE_W - 2*cm, PAGE_H - 1.5*cm, title)
    canvas.setFont('Helvetica', 8)
    canvas.drawString(2*cm, 1*cm, f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}  |  {user_name}')
    canvas.drawRightString(PAGE_W - 2*cm, 1*cm, f'Página {doc.page}')
    canvas.restoreState()


def _table_style(has_header=True):
    base = [
        ('FONTNAME',   (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE',   (0, 0), (-1, -1), 9),
        ('GRID',       (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, LIGHT]),
        ('VALIGN',     (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING',  (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING',   (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING',(0, 0), (-1, -1), 4),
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
        ['Ingresos', f"{currency_symbol}{summary['income']:,.0f}"],
        ['Gastos',   f"{currency_symbol}{summary['expense']:,.0f}"],
        ['Balance',  f"{currency_symbol}{summary['balance']:,.0f}"],
    ]
    kpi_table = Table(kpi_data, colWidths=[8*cm, 8*cm])
    kpi_table.setStyle(_table_style(has_header=False))
    story.append(kpi_table)
    story.append(Spacer(1, 0.5*cm))

    # Ingresos
    story.append(Paragraph('Ingresos', s['Section']))
    if data['incomes']:
        rows = [['Fecha', 'Tipo', 'Descripción', 'Método', 'Monto']]
        for r in data['incomes']:
            rows.append([
                r.get('date', ''), r.get('type_name', ''), r.get('description', ''),
                r.get('method_name', ''), f"{currency_symbol}{r['amount']:,.0f}"
            ])
        t = Table(rows, colWidths=[2.5*cm, 3*cm, 5*cm, 3*cm, 2.5*cm])
        t.setStyle(_table_style())
        story.append(t)
    else:
        story.append(Paragraph('Sin registros.', s['Normal']))

    story.append(Spacer(1, 0.5*cm))

    # Gastos
    story.append(Paragraph('Gastos', s['Section']))
    if data['expenses']:
        rows = [['Fecha', 'Categoría', 'Descripción', 'Método', 'Monto']]
        for r in data['expenses']:
            rows.append([
                r.get('date', ''), r.get('category_name', ''), r.get('description', ''),
                r.get('method_name', ''), f"{currency_symbol}{r['amount']:,.0f}"
            ])
        t = Table(rows, colWidths=[2.5*cm, 3*cm, 5*cm, 3*cm, 2.5*cm])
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

    rows = [['Mes', 'Ingresos', 'Gastos', 'Balance']]
    for r in data:
        rows.append([
            month_names[r['month']],
            f"{currency_symbol}{r['income']:,.0f}",
            f"{currency_symbol}{r['expense']:,.0f}",
            f"{currency_symbol}{r['balance']:,.0f}",
        ])
    total_income  = sum(r['income']  for r in data)
    total_expense = sum(r['expense'] for r in data)
    rows.append(['TOTAL', f"{currency_symbol}{total_income:,.0f}",
                 f"{currency_symbol}{total_expense:,.0f}",
                 f"{currency_symbol}{total_income - total_expense:,.0f}"])

    t = Table(rows, colWidths=[4*cm, 4*cm, 4*cm, 4*cm])
    style = _table_style()
    style.add('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold')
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

    if rows:
        total = sum(r['amount'] for r in rows)
        table_rows = [['Fecha', 'Descripción', 'Método', 'Recurrente', 'Monto']]
        for r in rows:
            table_rows.append([
                r.get('date', ''), r.get('description', ''),
                r.get('method_name', ''), 'Sí' if r.get('is_recurring') else 'No',
                f"{currency_symbol}{r['amount']:,.0f}"
            ])
        table_rows.append(['', '', '', 'TOTAL', f"{currency_symbol}{total:,.0f}"])
        t = Table(table_rows, colWidths=[2.5*cm, 6*cm, 3*cm, 2.5*cm, 2*cm])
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

    if rows:
        table_rows = [['Nombre', 'Categoría', 'Monto', 'Vencimiento', 'Estado']]
        for r in rows:
            table_rows.append([
                r.get('name', ''), r.get('category_name', ''),
                f"{currency_symbol}{r['amount']:,.0f}",
                r.get('due_date', ''), r.get('status_name', '')
            ])
        t = Table(table_rows, colWidths=[4*cm, 3*cm, 3*cm, 3*cm, 3*cm])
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

    if rows:
        table_rows = [['Período', 'Ingresos', 'Gastos', 'Balance Mes', 'Acumulado']]
        cumulative = 0
        for r in rows:
            cumulative += r['balance']
            table_rows.append([
                f"{month_names[r['month']]} {r['year']}",
                f"{currency_symbol}{r['income']:,.0f}",
                f"{currency_symbol}{r['expense']:,.0f}",
                f"{currency_symbol}{r['balance']:,.0f}",
                f"{currency_symbol}{cumulative:,.0f}",
            ])
        t = Table(table_rows, colWidths=[3.5*cm, 3.5*cm, 3.5*cm, 3.5*cm, 3*cm])
        t.setStyle(_table_style())
        story.append(t)

    doc.build(story, onFirstPage=partial(_header_footer, title=title, user_name=user_name),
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
