#!/usr/bin/env python3
"""Envío de correos HTML via SMTP."""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


def send_email(subject, body_html, smtp_server, smtp_port, smtp_user, smtp_password, recipient):
    """Envía un correo HTML. Retorna (True, msg) o (False, error).

    Puerto 465 → SMTP_SSL (SSL desde la conexión).
    Puerto 587 u otros → SMTP + STARTTLS.
    """
    msg = MIMEMultipart('alternative')
    msg['From']    = smtp_user
    msg['To']      = recipient
    msg['Subject'] = subject
    msg.attach(MIMEText(body_html, 'html', 'utf-8'))

    port = int(smtp_port)
    try:
        if port == 465:
            # SSL directo desde el inicio de la conexión
            with smtplib.SMTP_SSL(smtp_server, port, timeout=15) as server:
                server.login(smtp_user, smtp_password)
                server.sendmail(smtp_user, recipient, msg.as_string())
        else:
            # STARTTLS (587, 25, etc.)
            with smtplib.SMTP(smtp_server, port, timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(smtp_user, smtp_password)
                server.sendmail(smtp_user, recipient, msg.as_string())
        return True, 'Correo enviado correctamente.'
    except Exception as e:
        return False, str(e)


def build_debt_reminder_html(debt, days_remaining, user_name='Usuario'):
    """Genera el HTML del correo de recordatorio de deuda."""
    if days_remaining < 0:
        urgency = f'<span style="color:#E74C3C">VENCIDA hace {abs(days_remaining)} día(s)</span>'
    elif days_remaining == 0:
        urgency = '<span style="color:#E74C3C">VENCE HOY</span>'
    else:
        urgency = f'<span style="color:#F39C12">vence en {days_remaining} día(s)</span>'

    return f"""
    <html><body style="font-family:Arial,sans-serif;max-width:600px;margin:auto;padding:20px">
      <div style="background:#4F8EF7;color:white;padding:20px;border-radius:8px 8px 0 0">
        <h2 style="margin:0">⚠️ Recordatorio de Pago</h2>
      </div>
      <div style="background:#f9f9f9;padding:20px;border:1px solid #ddd;border-radius:0 0 8px 8px">
        <p>Hola <strong>{user_name}</strong>,</p>
        <p>Te recordamos que tienes un pago pendiente que {urgency}:</p>
        <table style="width:100%;border-collapse:collapse;margin:16px 0">
          <tr style="background:#e8f0fe">
            <td style="padding:10px;font-weight:bold">Concepto</td>
            <td style="padding:10px">{debt['name']}</td>
          </tr>
          <tr>
            <td style="padding:10px;font-weight:bold">Monto</td>
            <td style="padding:10px"><strong style="font-size:18px">${debt['amount']:,.0f}</strong></td>
          </tr>
          <tr style="background:#e8f0fe">
            <td style="padding:10px;font-weight:bold">Fecha límite</td>
            <td style="padding:10px">{debt['due_date']}</td>
          </tr>
          {'<tr><td style="padding:10px;font-weight:bold">Notas</td><td style="padding:10px">' + debt["notes"] + '</td></tr>' if debt.get('notes') else ''}
        </table>
        <p style="color:#888;font-size:12px;margin-top:24px">
          — Enviado por <strong>Financial Tracker</strong>
        </p>
      </div>
    </body></html>
    """


def build_test_email_html():
    return """
    <html><body style="font-family:Arial,sans-serif;max-width:600px;margin:auto;padding:20px">
      <div style="background:#2ECC71;color:white;padding:20px;border-radius:8px 8px 0 0">
        <h2 style="margin:0">✅ Correo de Prueba</h2>
      </div>
      <div style="background:#f9f9f9;padding:20px;border:1px solid #ddd;border-radius:0 0 8px 8px">
        <p>La configuración SMTP de <strong>Financial Tracker</strong> es correcta.</p>
        <p>Recibirás notificaciones de deudas en este correo.</p>
        <p style="color:#888;font-size:12px;margin-top:24px">— Financial Tracker</p>
      </div>
    </body></html>
    """
