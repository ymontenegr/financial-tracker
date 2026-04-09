#!/usr/bin/env python3
"""Funciones utilitarias: formateo de moneda, fechas, colores."""

from datetime import datetime, date
import calendar

MONTHS_ES = [
    '', 'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
]


def format_currency(amount, symbol='$', currency='COP'):
    """Formatea un monto según la moneda."""
    if currency == 'COP':
        return f"{symbol}{amount:,.0f}".replace(',', '.')
    return f"{symbol}{amount:,.2f}"


def format_date_display(date_str, fmt='dd/mm/yyyy'):
    """Convierte YYYY-MM-DD al formato de pantalla configurado."""
    if not date_str:
        return ''
    try:
        d = datetime.strptime(date_str[:10], '%Y-%m-%d')
        if fmt == 'dd/mm/yyyy':
            return d.strftime('%d/%m/%Y')
        return d.strftime('%m/%d/%Y')
    except ValueError:
        return date_str


def parse_date_input(text, fmt='dd/mm/yyyy'):
    """Convierte texto ingresado por el usuario a YYYY-MM-DD."""
    text = text.strip()
    try:
        if fmt == 'dd/mm/yyyy':
            d = datetime.strptime(text, '%d/%m/%Y')
        else:
            d = datetime.strptime(text, '%m/%d/%Y')
        return d.date().isoformat()
    except ValueError:
        # Intenta ISO directo
        try:
            datetime.strptime(text, '%Y-%m-%d')
            return text
        except ValueError:
            return None


def today_display(fmt='dd/mm/yyyy'):
    """Retorna la fecha de hoy en formato de pantalla."""
    return format_date_display(date.today().isoformat(), fmt)


def today_iso():
    return date.today().isoformat()


def month_name(month_number):
    return MONTHS_ES[month_number] if 1 <= month_number <= 12 else ''


def days_until(date_str):
    """Retorna días hasta una fecha futura (negativo si ya pasó)."""
    try:
        d = datetime.strptime(date_str[:10], '%Y-%m-%d').date()
        return (d - date.today()).days
    except (ValueError, TypeError):
        return None


def urgency_label(days):
    """Retorna (emoji, css_class) según urgencia."""
    if days is None:
        return ('', '')
    if days < 0:
        return ('🔴', 'debt-overdue')
    if days <= 7:
        return ('🟡', 'debt-warning')
    return ('🟢', 'debt-ok')


def hex_to_rgb(hex_color):
    """Convierte #RRGGBB a (r, g, b) en rango 0-1."""
    h = hex_color.lstrip('#')
    try:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return r / 255, g / 255, b / 255
    except (ValueError, IndexError):
        return 0.31, 0.56, 0.97  # azul por defecto
