#!/usr/bin/env python3
"""
Notificador de deudas — corre en background thread.
- Verifica deudas según días de anticipación individuales
- Evita reenvío si ya se notificó hoy (notification_log)
- Envía emails HTML por deuda
"""

import threading
import time
from gi.repository import GLib

from utils.email_sender import send_email, build_debt_reminder_html
from utils.helpers import days_until


class Notifier:
    def __init__(self, db, toast_callback=None):
        self.db = db
        self.toast_callback = toast_callback
        self.running = False

    def start(self):
        self.running = True
        t = threading.Thread(target=self._loop, daemon=True)
        t.start()

    def stop(self):
        self.running = False

    def _loop(self):
        # Verificar al inicio y luego cada 12 horas
        self._check()
        while self.running:
            time.sleep(43200)
            self._check()

    def _check(self):
        smtp_server   = self.db.get_setting('smtp_server') or ''
        smtp_port     = self.db.get_setting('smtp_port') or '587'
        smtp_user     = self.db.get_setting('smtp_user') or ''
        smtp_password = self.db.get_smtp_password()
        smtp_ready    = all([smtp_server, smtp_user, smtp_password])

        user_name  = self.db.get_setting('user_name') or 'Usuario'
        all_debts  = self.db.get_debts(status_id=1)  # solo Pendientes

        notified_count = 0

        for debt in all_debts:
            days = days_until(debt['due_date'])
            if days is None:
                continue

            notify_days = int(debt.get('notify_days_before') or 5)

            # Solo notificar si está dentro del rango y no se ha enviado hoy
            if days > notify_days:
                continue
            if self.db.was_notified_today(debt['id']):
                continue

            recipient = debt.get('notify_email') or self.db.get_setting('smtp_recipient') or ''
            if not recipient:
                continue

            if smtp_ready:
                subject = f"⚠️ Recordatorio de pago: {debt['name']} vence el {debt['due_date']}"
                body    = build_debt_reminder_html(debt, days, user_name)
                ok, msg = send_email(
                    subject, body, smtp_server, smtp_port,
                    smtp_user, smtp_password, recipient
                )
                status = 'Enviado' if ok else 'Error'
                error  = None if ok else msg
                self.db.log_notification(debt['id'], recipient, status, error)
                if ok:
                    notified_count += 1

        if notified_count > 0 and self.toast_callback:
            GLib.idle_add(
                self.toast_callback,
                f'Se enviaron {notified_count} notificación(es) de deudas próximas.'
            )

    def send_test_email(self, smtp_server, smtp_port, smtp_user, smtp_password, recipient):
        from utils.email_sender import build_test_email_html
        subject = 'Financial Tracker — Correo de prueba'
        body    = build_test_email_html()
        return send_email(subject, body, smtp_server, smtp_port, smtp_user, smtp_password, recipient)
