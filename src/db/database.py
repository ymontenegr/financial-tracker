#!/usr/bin/env python3
"""
Base de datos SQLite para Financial Tracker.
Schema completo con 10 tablas + operaciones CRUD.
"""

import sqlite3
import os
from datetime import datetime, date

try:
    import keyring
    _KEYRING_AVAILABLE = True
except ImportError:
    _KEYRING_AVAILABLE = False

_KEYRING_SERVICE = 'financial-tracker'
_KEYRING_USERNAME = 'smtp_password'

DB_PATH = os.path.join(os.path.expanduser('~'), '.local', 'share', 'financial-tracker', 'financial_tracker.db')


class Database:
    def __init__(self, db_path=None):
        self.db_path = db_path or DB_PATH
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_schema()
        self._seed_data()

    # ------------------------------------------------------------------
    # SCHEMA
    # ------------------------------------------------------------------
    def _init_schema(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            c.executescript('''
                CREATE TABLE IF NOT EXISTS income_types (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    name       TEXT NOT NULL,
                    icon       TEXT DEFAULT 'wallet-symbolic',
                    is_active  BOOLEAN DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS expense_categories (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    name       TEXT NOT NULL,
                    icon       TEXT DEFAULT 'tag-symbolic',
                    color      TEXT DEFAULT '#4F8EF7',
                    is_active  BOOLEAN DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS payment_methods (
                    id        INTEGER PRIMARY KEY AUTOINCREMENT,
                    name      TEXT NOT NULL,
                    icon      TEXT DEFAULT 'credit-card-symbolic',
                    is_active BOOLEAN DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS debt_statuses (
                    id    INTEGER PRIMARY KEY AUTOINCREMENT,
                    name  TEXT NOT NULL,
                    color TEXT DEFAULT '#F39C12'
                );

                CREATE TABLE IF NOT EXISTS income_records (
                    id                INTEGER PRIMARY KEY AUTOINCREMENT,
                    income_type_id    INTEGER,
                    amount            REAL NOT NULL,
                    description       TEXT,
                    date              DATE NOT NULL,
                    payment_method_id INTEGER,
                    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (income_type_id)    REFERENCES income_types(id),
                    FOREIGN KEY (payment_method_id) REFERENCES payment_methods(id)
                );

                CREATE TABLE IF NOT EXISTS expense_records (
                    id                INTEGER PRIMARY KEY AUTOINCREMENT,
                    category_id       INTEGER,
                    amount            REAL NOT NULL,
                    description       TEXT NOT NULL,
                    date              DATE NOT NULL,
                    payment_method_id INTEGER,
                    is_recurring      BOOLEAN DEFAULT 0,
                    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (category_id)       REFERENCES expense_categories(id),
                    FOREIGN KEY (payment_method_id) REFERENCES payment_methods(id)
                );

                CREATE TABLE IF NOT EXISTS debts (
                    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
                    name               TEXT NOT NULL,
                    category_id        INTEGER,
                    amount             REAL NOT NULL,
                    due_date           DATE NOT NULL,
                    status_id          INTEGER DEFAULT 1,
                    notify_days_before INTEGER DEFAULT 5,
                    notify_email       TEXT,
                    notes              TEXT,
                    created_at         DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (category_id) REFERENCES expense_categories(id),
                    FOREIGN KEY (status_id)   REFERENCES debt_statuses(id)
                );

                CREATE TABLE IF NOT EXISTS notification_log (
                    id            INTEGER PRIMARY KEY AUTOINCREMENT,
                    debt_id       INTEGER,
                    sent_at       DATETIME DEFAULT CURRENT_TIMESTAMP,
                    email_to      TEXT,
                    status        TEXT,
                    error_message TEXT,
                    FOREIGN KEY (debt_id) REFERENCES debts(id)
                );

                CREATE TABLE IF NOT EXISTS app_settings (
                    key         TEXT PRIMARY KEY,
                    value       TEXT,
                    description TEXT
                );

                CREATE TABLE IF NOT EXISTS budget_goals (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    category_id INTEGER NOT NULL,
                    month       INTEGER NOT NULL,
                    year        INTEGER NOT NULL,
                    amount      REAL NOT NULL,
                    FOREIGN KEY (category_id) REFERENCES expense_categories(id),
                    UNIQUE(category_id, month, year)
                );

                CREATE TABLE IF NOT EXISTS audit_log (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    table_name TEXT,
                    record_id  INTEGER,
                    action     TEXT,
                    field_name TEXT,
                    old_value  TEXT,
                    new_value  TEXT,
                    user_name  TEXT,
                    changed_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
            ''')
            conn.commit()
        self._migrate_schema()

    # ------------------------------------------------------------------
    # SEED DATA
    # ------------------------------------------------------------------
    def _seed_data(self):
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()

            # Expense categories
            c.execute('SELECT COUNT(*) FROM expense_categories')
            if c.fetchone()[0] == 0:
                categories = [
                    ('Servicios Públicos',  'emoji-objects-symbolic',   '#FF6B35'),
                    ('Alimentación',        'fork-and-knife-symbolic',   '#4ECDC4'),
                    ('Transporte',          'bus-symbolic',              '#45B7D1'),
                    ('Salud',               'heart-symbolic',            '#96CEB4'),
                    ('Entretenimiento',     'applications-games-symbolic','#FFEAA7'),
                    ('Educación',           'open-book-symbolic',        '#DDA0DD'),
                    ('Arriendo/Vivienda',   'home-symbolic',             '#98D8C8'),
                    ('Ropa y Calzado',      'emoji-clothing-symbolic',   '#F7DC6F'),
                    ('Telecomunicaciones',  'phone-symbolic',            '#85C1E9'),
                    ('Otros',               'list-compact-symbolic',     '#ABB2B9'),
                ]
                c.executemany(
                    'INSERT INTO expense_categories (name, icon, color) VALUES (?, ?, ?)',
                    categories
                )

            # Income types
            c.execute('SELECT COUNT(*) FROM income_types')
            if c.fetchone()[0] == 0:
                income_types = [
                    ('Salario',              'wallet-symbolic'),
                    ('Freelance/Honorarios', 'briefcase-symbolic'),
                    ('Arriendo recibido',    'home-symbolic'),
                    ('Otros ingresos',       'plus-symbolic'),
                ]
                c.executemany('INSERT INTO income_types (name, icon) VALUES (?, ?)', income_types)

            # Payment methods
            c.execute('SELECT COUNT(*) FROM payment_methods')
            if c.fetchone()[0] == 0:
                methods = [
                    ('Efectivo',            'money-symbolic'),
                    ('Tarjeta Débito',      'credit-card-symbolic'),
                    ('Tarjeta Crédito',     'credit-card-symbolic'),
                    ('Transferencia Bancaria','send-to-symbolic'),
                    ('Billetera Digital',   'phone-symbolic'),
                ]
                c.executemany('INSERT INTO payment_methods (name, icon) VALUES (?, ?)', methods)

            # Debt statuses
            c.execute('SELECT COUNT(*) FROM debt_statuses')
            if c.fetchone()[0] == 0:
                statuses = [
                    ('Pendiente', '#F39C12'),
                    ('Pagado',    '#2ECC71'),
                    ('Vencido',   '#E74C3C'),
                ]
                c.executemany('INSERT INTO debt_statuses (name, color) VALUES (?, ?)', statuses)

            # App settings
            c.execute('SELECT COUNT(*) FROM app_settings')
            if c.fetchone()[0] == 0:
                settings = [
                    ('user_name',        'Usuario',      'Nombre del usuario'),
                    ('currency',         'COP',          'Moneda'),
                    ('currency_symbol',  '$',            'Símbolo de moneda'),
                    ('date_format',      'dd/mm/yyyy',   'Formato de fecha'),
                    ('theme',            'light',        'Tema visual'),
                    ('initial_balance',  '0',            'Saldo inicial de referencia'),
                    ('notify_days_ahead','5',            'Días anticipación notificaciones globales'),
                    ('smtp_server',      '',             'Servidor SMTP'),
                    ('smtp_port',        '587',          'Puerto SMTP'),
                    ('smtp_user',        '',             'Usuario SMTP'),
                    ('smtp_recipient',   '',             'Correo destinatario por defecto'),
                ]
                c.executemany(
                    'INSERT INTO app_settings (key, value, description) VALUES (?, ?, ?)',
                    settings
                )
            conn.commit()

    # ------------------------------------------------------------------
    # MIGRACIÓN DE SCHEMA (idempotente)
    # ------------------------------------------------------------------
    def _migrate_schema(self):
        """Añade columnas nuevas sin romper bases de datos existentes."""
        migrations = [
            ('audit_log', 'field_name', 'TEXT'),
            ('audit_log', 'user_name',  'TEXT'),
        ]
        with sqlite3.connect(self.db_path) as conn:
            for table, column, col_type in migrations:
                try:
                    conn.execute(f'ALTER TABLE {table} ADD COLUMN {column} {col_type}')
                    conn.commit()
                except sqlite3.OperationalError:
                    pass  # columna ya existe

    # ------------------------------------------------------------------
    # HELPERS INTERNOS
    # ------------------------------------------------------------------
    def _fetchall(self, sql, params=()):
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            return [dict(r) for r in conn.execute(sql, params).fetchall()]

    def _fetchone(self, sql, params=()):
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(sql, params).fetchone()
            return dict(row) if row else None

    def _execute(self, sql, params=()):
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute(sql, params)
            conn.commit()
            return cur.lastrowid

    def _get_current_user(self):
        """Retorna el nombre de usuario configurado en app_settings."""
        return self.get_setting('user_name') or 'Usuario'

    def _log_field(self, conn, table_name, record_id, action, field_name,
                   old_value, new_value):
        """Inserta una fila en audit_log usando una conexión existente (atómico)."""
        conn.execute(
            '''INSERT INTO audit_log
               (table_name, record_id, action, field_name, old_value, new_value, user_name)
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (table_name, record_id, action, field_name,
             str(old_value) if old_value is not None else None,
             str(new_value) if new_value is not None else None,
             self._get_current_user())
        )

    # ------------------------------------------------------------------
    # APP SETTINGS
    # ------------------------------------------------------------------
    def get_setting(self, key):
        row = self._fetchone('SELECT value FROM app_settings WHERE key = ?', (key,))
        return row['value'] if row else None

    _AUDITABLE_SETTINGS = {
        'user_name', 'currency', 'currency_symbol',
        'initial_balance', 'date_format', 'theme'
    }

    def set_setting(self, key, value):
        if key in self._AUDITABLE_SETTINGS:
            old_val = self.get_setting(key)
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    'INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)',
                    (key, value)
                )
                if str(old_val) != str(value):
                    self._log_field(conn, 'app_settings', 0, 'UPDATE',
                                    key, old_val, value)
                conn.commit()
        else:
            self._execute(
                'INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)',
                (key, value)
            )

    def get_all_settings(self):
        return {r['key']: r['value'] for r in self._fetchall('SELECT key, value FROM app_settings')}

    # SMTP password via keyring
    def get_smtp_password(self):
        if _KEYRING_AVAILABLE:
            return keyring.get_password(_KEYRING_SERVICE, _KEYRING_USERNAME) or ''
        return self.get_setting('smtp_password') or ''

    def set_smtp_password(self, password):
        if _KEYRING_AVAILABLE:
            keyring.set_password(_KEYRING_SERVICE, _KEYRING_USERNAME, password or '')
        else:
            self.set_setting('smtp_password', password)

    # ------------------------------------------------------------------
    # INCOME TYPES
    # ------------------------------------------------------------------
    def get_income_types(self, active_only=True):
        sql = 'SELECT * FROM income_types'
        if active_only:
            sql += ' WHERE is_active = 1'
        return self._fetchall(sql + ' ORDER BY name')

    def add_income_type(self, name, icon='wallet-symbolic'):
        return self._execute(
            'INSERT INTO income_types (name, icon) VALUES (?, ?)', (name, icon)
        )

    def update_income_type(self, id_, name, icon, is_active):
        self._execute(
            'UPDATE income_types SET name=?, icon=?, is_active=? WHERE id=?',
            (name, icon, is_active, id_)
        )

    def delete_income_type(self, id_):
        self._execute('DELETE FROM income_types WHERE id = ?', (id_,))

    # ------------------------------------------------------------------
    # EXPENSE CATEGORIES
    # ------------------------------------------------------------------
    def get_expense_categories(self, active_only=True):
        sql = 'SELECT * FROM expense_categories'
        if active_only:
            sql += ' WHERE is_active = 1'
        return self._fetchall(sql + ' ORDER BY name')

    def add_expense_category(self, name, icon='tag-symbolic', color='#4F8EF7'):
        return self._execute(
            'INSERT INTO expense_categories (name, icon, color) VALUES (?, ?, ?)',
            (name, icon, color)
        )

    def update_expense_category(self, id_, name, icon, color, is_active):
        self._execute(
            'UPDATE expense_categories SET name=?, icon=?, color=?, is_active=? WHERE id=?',
            (name, icon, color, is_active, id_)
        )

    def can_delete_expense_category(self, id_):
        row = self._fetchone(
            'SELECT COUNT(*) as n FROM expense_records WHERE category_id = ?', (id_,)
        )
        return row['n'] == 0

    def delete_expense_category(self, id_):
        self._execute('DELETE FROM expense_categories WHERE id = ?', (id_,))

    # ------------------------------------------------------------------
    # PAYMENT METHODS
    # ------------------------------------------------------------------
    def get_payment_methods(self, active_only=True):
        sql = 'SELECT * FROM payment_methods'
        if active_only:
            sql += ' WHERE is_active = 1'
        return self._fetchall(sql + ' ORDER BY name')

    def add_payment_method(self, name, icon='credit-card-symbolic'):
        return self._execute(
            'INSERT INTO payment_methods (name, icon) VALUES (?, ?)', (name, icon)
        )

    def update_payment_method(self, id_, name, icon, is_active):
        self._execute(
            'UPDATE payment_methods SET name=?, icon=?, is_active=? WHERE id=?',
            (name, icon, is_active, id_)
        )

    # ------------------------------------------------------------------
    # DEBT STATUSES
    # ------------------------------------------------------------------
    def get_debt_statuses(self):
        return self._fetchall('SELECT * FROM debt_statuses ORDER BY id')

    def update_debt_status(self, id_, name, color):
        self._execute(
            'UPDATE debt_statuses SET name=?, color=? WHERE id=?', (name, color, id_)
        )

    # ------------------------------------------------------------------
    # INCOME RECORDS
    # ------------------------------------------------------------------
    _INCOME_FIELDS = ['income_type_id', 'amount', 'description', 'date', 'payment_method_id']

    def add_income(self, income_type_id, amount, description, date_str, payment_method_id):
        new_vals = dict(zip(self._INCOME_FIELDS,
                            [income_type_id, amount, description, date_str, payment_method_id]))
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute(
                '''INSERT INTO income_records
                   (income_type_id, amount, description, date, payment_method_id)
                   VALUES (?, ?, ?, ?, ?)''',
                (income_type_id, amount, description, date_str, payment_method_id)
            )
            rid = cur.lastrowid
            for field, val in new_vals.items():
                self._log_field(conn, 'income_records', rid, 'INSERT', field, None, val)
            conn.commit()
        return rid

    def update_income(self, id_, income_type_id, amount, description, date_str, payment_method_id):
        new_vals = dict(zip(self._INCOME_FIELDS,
                            [income_type_id, amount, description, date_str, payment_method_id]))
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            old = dict(conn.execute(
                'SELECT * FROM income_records WHERE id=?', (id_,)
            ).fetchone() or {})
            conn.row_factory = None
            conn.execute(
                '''UPDATE income_records
                   SET income_type_id=?, amount=?, description=?, date=?, payment_method_id=?
                   WHERE id=?''',
                (income_type_id, amount, description, date_str, payment_method_id, id_)
            )
            for field, new_val in new_vals.items():
                old_val = old.get(field)
                if str(old_val) != str(new_val):
                    self._log_field(conn, 'income_records', id_, 'UPDATE',
                                    field, old_val, new_val)
            conn.commit()

    def delete_income(self, id_):
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            old = dict(conn.execute(
                'SELECT * FROM income_records WHERE id=?', (id_,)
            ).fetchone() or {})
            conn.row_factory = None
            conn.execute('DELETE FROM income_records WHERE id=?', (id_,))
            for field in self._INCOME_FIELDS:
                self._log_field(conn, 'income_records', id_, 'DELETE',
                                field, old.get(field), None)
            conn.commit()

    def get_incomes(self, year, month, income_type_id=None, payment_method_id=None):
        sql = '''
            SELECT ir.*, it.name AS type_name, pm.name AS method_name
            FROM income_records ir
            LEFT JOIN income_types it ON ir.income_type_id = it.id
            LEFT JOIN payment_methods pm ON ir.payment_method_id = pm.id
            WHERE strftime('%Y', ir.date) = ? AND strftime('%m', ir.date) = ?
        '''
        params = [str(year), f'{month:02d}']
        if income_type_id:
            sql += ' AND ir.income_type_id = ?'
            params.append(income_type_id)
        if payment_method_id:
            sql += ' AND ir.payment_method_id = ?'
            params.append(payment_method_id)
        sql += ' ORDER BY ir.date DESC'
        return self._fetchall(sql, params)

    def get_income_total(self, year, month):
        row = self._fetchone(
            '''SELECT COALESCE(SUM(amount), 0) AS total FROM income_records
               WHERE strftime('%Y', date) = ? AND strftime('%m', date) = ?''',
            (str(year), f'{month:02d}')
        )
        return row['total']

    # ------------------------------------------------------------------
    # EXPENSE RECORDS
    # ------------------------------------------------------------------
    _EXPENSE_FIELDS = ['category_id', 'amount', 'description', 'date',
                       'payment_method_id', 'is_recurring']

    def add_expense(self, category_id, amount, description, date_str,
                    payment_method_id, is_recurring=False):
        new_vals = dict(zip(self._EXPENSE_FIELDS,
                            [category_id, amount, description, date_str,
                             payment_method_id, is_recurring]))
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute(
                '''INSERT INTO expense_records
                   (category_id, amount, description, date, payment_method_id, is_recurring)
                   VALUES (?, ?, ?, ?, ?, ?)''',
                (category_id, amount, description, date_str, payment_method_id, is_recurring)
            )
            rid = cur.lastrowid
            for field, val in new_vals.items():
                self._log_field(conn, 'expense_records', rid, 'INSERT', field, None, val)
            conn.commit()
        return rid

    def update_expense(self, id_, category_id, amount, description, date_str,
                       payment_method_id, is_recurring):
        new_vals = dict(zip(self._EXPENSE_FIELDS,
                            [category_id, amount, description, date_str,
                             payment_method_id, is_recurring]))
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            old = dict(conn.execute(
                'SELECT * FROM expense_records WHERE id=?', (id_,)
            ).fetchone() or {})
            conn.row_factory = None
            conn.execute(
                '''UPDATE expense_records
                   SET category_id=?, amount=?, description=?, date=?,
                       payment_method_id=?, is_recurring=?
                   WHERE id=?''',
                (category_id, amount, description, date_str,
                 payment_method_id, is_recurring, id_)
            )
            for field, new_val in new_vals.items():
                old_val = old.get(field)
                if str(old_val) != str(new_val):
                    self._log_field(conn, 'expense_records', id_, 'UPDATE',
                                    field, old_val, new_val)
            conn.commit()

    def delete_expense(self, id_):
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            old = dict(conn.execute(
                'SELECT * FROM expense_records WHERE id=?', (id_,)
            ).fetchone() or {})
            conn.row_factory = None
            conn.execute('DELETE FROM expense_records WHERE id=?', (id_,))
            for field in self._EXPENSE_FIELDS:
                self._log_field(conn, 'expense_records', id_, 'DELETE',
                                field, old.get(field), None)
            conn.commit()

    def duplicate_expense(self, id_):
        row = self._fetchone('SELECT * FROM expense_records WHERE id = ?', (id_,))
        if row:
            return self.add_expense(
                row['category_id'], row['amount'], row['description'],
                date.today().isoformat(), row['payment_method_id'], row['is_recurring']
            )

    def get_expenses(self, year, month, category_id=None, payment_method_id=None, recurring_only=False):
        sql = '''
            SELECT er.*, ec.name AS category_name, ec.color AS category_color,
                   pm.name AS method_name
            FROM expense_records er
            LEFT JOIN expense_categories ec ON er.category_id = ec.id
            LEFT JOIN payment_methods pm ON er.payment_method_id = pm.id
            WHERE strftime('%Y', er.date) = ? AND strftime('%m', er.date) = ?
        '''
        params = [str(year), f'{month:02d}']
        if category_id:
            sql += ' AND er.category_id = ?'
            params.append(category_id)
        if payment_method_id:
            sql += ' AND er.payment_method_id = ?'
            params.append(payment_method_id)
        if recurring_only:
            sql += ' AND er.is_recurring = 1'
        sql += ' ORDER BY er.date DESC'
        return self._fetchall(sql, params)

    def get_expense_total(self, year, month):
        row = self._fetchone(
            '''SELECT COALESCE(SUM(amount), 0) AS total FROM expense_records
               WHERE strftime('%Y', date) = ? AND strftime('%m', date) = ?''',
            (str(year), f'{month:02d}')
        )
        return row['total']

    def get_top_categories(self, months=3):
        """Top 10 categorías por frecuencia de uso en los últimos N meses."""
        return self._fetchall(
            '''SELECT ec.name, ec.color, ec.icon,
                      COUNT(*) AS frequency, SUM(er.amount) AS total
               FROM expense_records er
               LEFT JOIN expense_categories ec ON er.category_id = ec.id
               WHERE er.date >= date('now', ?)
               GROUP BY er.category_id
               ORDER BY frequency DESC
               LIMIT 10''',
            (f'-{months} months',)
        )

    def get_recurring_expenses(self):
        """Gastos marcados como recurrentes."""
        return self._fetchall(
            '''SELECT er.*, ec.name AS category_name
               FROM expense_records er
               LEFT JOIN expense_categories ec ON er.category_id = ec.id
               WHERE er.is_recurring = 1
               ORDER BY er.date DESC'''
        )

    # ------------------------------------------------------------------
    # DEBTS
    # ------------------------------------------------------------------
    def add_debt(self, name, category_id, amount, due_date, notify_days_before, notify_email, notes):
        return self._execute(
            '''INSERT INTO debts
               (name, category_id, amount, due_date, notify_days_before, notify_email, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (name, category_id, amount, due_date, notify_days_before, notify_email, notes)
        )

    def update_debt(self, id_, name, category_id, amount, due_date, notify_days_before, notify_email, notes):
        self._execute(
            '''UPDATE debts
               SET name=?, category_id=?, amount=?, due_date=?, notify_days_before=?,
                   notify_email=?, notes=?
               WHERE id=?''',
            (name, category_id, amount, due_date, notify_days_before, notify_email, notes, id_)
        )

    def update_debt_status_id(self, id_, status_id):
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            old = dict(conn.execute(
                'SELECT status_id FROM debts WHERE id=?', (id_,)
            ).fetchone() or {})
            conn.row_factory = None
            conn.execute('UPDATE debts SET status_id=? WHERE id=?', (status_id, id_))
            old_val = old.get('status_id')
            if str(old_val) != str(status_id):
                self._log_field(conn, 'debts', id_, 'UPDATE',
                                'status_id', old_val, status_id)
            conn.commit()

    def delete_debt(self, id_):
        self._execute('DELETE FROM debts WHERE id = ?', (id_,))

    def get_debts(self, status_id=None, year=None, month=None):
        sql = '''
            SELECT d.*, ec.name AS category_name, ds.name AS status_name, ds.color AS status_color
            FROM debts d
            LEFT JOIN expense_categories ec ON d.category_id = ec.id
            LEFT JOIN debt_statuses ds ON d.status_id = ds.id
            WHERE 1=1
        '''
        params = []
        if status_id:
            sql += ' AND d.status_id = ?'
            params.append(status_id)
        if year and month:
            sql += " AND strftime('%Y', d.due_date) = ? AND strftime('%m', d.due_date) = ?"
            params += [str(year), f'{month:02d}']
        sql += ' ORDER BY d.due_date ASC'
        return self._fetchall(sql, params)

    def get_upcoming_debts(self, days=7):
        return self._fetchall(
            '''SELECT d.*, ds.name AS status_name, ds.color AS status_color
               FROM debts d
               LEFT JOIN debt_statuses ds ON d.status_id = ds.id
               WHERE d.status_id = 1
               AND d.due_date >= date('now')
               AND d.due_date <= date('now', ?)
               ORDER BY d.due_date ASC''',
            (f'+{int(days)} days',)
        )

    def get_pending_debts_total(self, year, month):
        row = self._fetchone(
            '''SELECT COALESCE(SUM(amount), 0) AS total FROM debts
               WHERE status_id = 1
               AND strftime('%Y', due_date) = ? AND strftime('%m', due_date) = ?''',
            (str(year), f'{month:02d}')
        )
        return row['total']

    # ------------------------------------------------------------------
    # NOTIFICATION LOG
    # ------------------------------------------------------------------
    def log_notification(self, debt_id, email_to, status, error_message=None):
        self._execute(
            '''INSERT INTO notification_log (debt_id, email_to, status, error_message)
               VALUES (?, ?, ?, ?)''',
            (debt_id, email_to, status, error_message)
        )

    def was_notified_today(self, debt_id):
        row = self._fetchone(
            '''SELECT COUNT(*) AS n FROM notification_log
               WHERE debt_id = ? AND date(sent_at) = date('now') AND status = 'Enviado' ''',
            (debt_id,)
        )
        return row['n'] > 0

    def get_notification_log(self, limit=100):
        return self._fetchall(
            '''SELECT nl.*, d.name AS debt_name
               FROM notification_log nl
               LEFT JOIN debts d ON nl.debt_id = d.id
               ORDER BY nl.sent_at DESC
               LIMIT ?''',
            (limit,)
        )

    # ------------------------------------------------------------------
    # DASHBOARD DATA
    # ------------------------------------------------------------------
    def get_monthly_summary(self, year, month):
        income  = self.get_income_total(year, month)
        expense = self.get_expense_total(year, month)
        debts   = self.get_pending_debts_total(year, month)
        return {
            'income':  income,
            'expense': expense,
            'balance': income - expense,
            'pending_debts': debts,
        }

    def get_weekly_breakdown(self, year, month):
        rows_i = self._fetchall(
            '''SELECT
                CASE
                    WHEN CAST(strftime('%d', date) AS INTEGER) <= 7  THEN 1
                    WHEN CAST(strftime('%d', date) AS INTEGER) <= 14 THEN 2
                    WHEN CAST(strftime('%d', date) AS INTEGER) <= 21 THEN 3
                    ELSE 4
                END AS week,
                SUM(amount) AS total
               FROM income_records
               WHERE strftime('%Y', date) = ? AND strftime('%m', date) = ?
               GROUP BY week ORDER BY week''',
            (str(year), f'{month:02d}')
        )
        rows_e = self._fetchall(
            '''SELECT
                CASE
                    WHEN CAST(strftime('%d', date) AS INTEGER) <= 7  THEN 1
                    WHEN CAST(strftime('%d', date) AS INTEGER) <= 14 THEN 2
                    WHEN CAST(strftime('%d', date) AS INTEGER) <= 21 THEN 3
                    ELSE 4
                END AS week,
                SUM(amount) AS total
               FROM expense_records
               WHERE strftime('%Y', date) = ? AND strftime('%m', date) = ?
               GROUP BY week ORDER BY week''',
            (str(year), f'{month:02d}')
        )
        income_by_week  = {r['week']: r['total'] for r in rows_i}
        expense_by_week = {r['week']: r['total'] for r in rows_e}
        result = []
        for w in range(1, 5):
            result.append({
                'week':    f'Sem {w}',
                'income':  income_by_week.get(w, 0),
                'expense': expense_by_week.get(w, 0),
            })
        return result

    def get_expense_by_category(self, year, month):
        return self._fetchall(
            '''SELECT er.category_id, ec.name, ec.color, SUM(er.amount) AS total
               FROM expense_records er
               LEFT JOIN expense_categories ec ON er.category_id = ec.id
               WHERE strftime('%Y', er.date) = ? AND strftime('%m', er.date) = ?
               GROUP BY er.category_id
               ORDER BY total DESC''',
            (str(year), f'{month:02d}')
        )

    def get_balance_evolution(self, year, month):
        income_by_day = {
            r['date']: r['total']
            for r in self._fetchall(
                '''SELECT date, SUM(amount) AS total FROM income_records
                   WHERE strftime('%Y', date) = ? AND strftime('%m', date) = ?
                   GROUP BY date ORDER BY date''',
                (str(year), f'{month:02d}')
            )
        }
        expense_by_day = {
            r['date']: r['total']
            for r in self._fetchall(
                '''SELECT date, SUM(amount) AS total FROM expense_records
                   WHERE strftime('%Y', date) = ? AND strftime('%m', date) = ?
                   GROUP BY date ORDER BY date''',
                (str(year), f'{month:02d}')
            )
        }
        all_dates = sorted(set(list(income_by_day.keys()) + list(expense_by_day.keys())))
        cumulative = float(self.get_setting('initial_balance') or 0)
        result = []
        for d in all_dates:
            cumulative += income_by_day.get(d, 0) - expense_by_day.get(d, 0)
            result.append({'date': d, 'balance': cumulative})
        return result

    def get_recent_transactions(self, limit=5):
        incomes = self._fetchall(
            '''SELECT 'income' AS type, ir.date, ir.amount, ir.description,
                      it.name AS category
               FROM income_records ir
               LEFT JOIN income_types it ON ir.income_type_id = it.id
               ORDER BY ir.date DESC LIMIT ?''',
            (limit,)
        )
        expenses = self._fetchall(
            '''SELECT 'expense' AS type, er.date, er.amount, er.description,
                      ec.name AS category
               FROM expense_records er
               LEFT JOIN expense_categories ec ON er.category_id = ec.id
               ORDER BY er.date DESC LIMIT ?''',
            (limit,)
        )
        combined = sorted(incomes + expenses, key=lambda r: r['date'], reverse=True)
        return combined[:limit]

    # ------------------------------------------------------------------
    # BUDGET GOALS
    # ------------------------------------------------------------------
    def get_budget_goals(self, year, month):
        return self._fetchall(
            '''SELECT bg.*, ec.name AS category_name, ec.color AS category_color
               FROM budget_goals bg
               LEFT JOIN expense_categories ec ON bg.category_id = ec.id
               WHERE bg.year = ? AND bg.month = ?''',
            (year, month)
        )

    def set_budget_goal(self, category_id, year, month, amount):
        self._execute(
            '''INSERT OR REPLACE INTO budget_goals (category_id, year, month, amount)
               VALUES (?, ?, ?, ?)''',
            (category_id, year, month, amount)
        )

    def delete_budget_goal(self, id_):
        self._execute('DELETE FROM budget_goals WHERE id = ?', (id_,))

    # ------------------------------------------------------------------
    # REPORTS
    # ------------------------------------------------------------------
    def get_monthly_report(self, year, month):
        incomes  = self.get_incomes(year, month)
        expenses = self.get_expenses(year, month)
        summary  = self.get_monthly_summary(year, month)
        return {'incomes': incomes, 'expenses': expenses, 'summary': summary}

    def get_annual_report(self, year):
        rows = []
        for m in range(1, 13):
            s = self.get_monthly_summary(year, m)
            s['month'] = m
            rows.append(s)
        return rows

    def get_category_report(self, category_id, start_year, start_month, end_year, end_month):
        start = f'{start_year}-{start_month:02d}-01'
        end   = f'{end_year}-{end_month:02d}-31'
        return self._fetchall(
            '''SELECT er.*, pm.name AS method_name
               FROM expense_records er
               LEFT JOIN payment_methods pm ON er.payment_method_id = pm.id
               WHERE er.category_id = ? AND er.date BETWEEN ? AND ?
               ORDER BY er.date DESC''',
            (category_id, start, end)
        )

    def get_debt_report(self, status_id=None, start_year=None, start_month=None,
                        end_year=None, end_month=None):
        sql = '''
            SELECT d.*, ds.name AS status_name, ds.color AS status_color,
                   ec.name AS category_name
            FROM debts d
            LEFT JOIN debt_statuses ds ON d.status_id = ds.id
            LEFT JOIN expense_categories ec ON d.category_id = ec.id
            WHERE 1=1
        '''
        params = []
        if status_id:
            sql += ' AND d.status_id = ?'
            params.append(status_id)
        if start_year and start_month:
            sql += " AND d.due_date >= ?"
            params.append(f'{start_year}-{start_month:02d}-01')
        if end_year and end_month:
            sql += " AND d.due_date <= ?"
            params.append(f'{end_year}-{end_month:02d}-31')
        sql += ' ORDER BY d.due_date ASC'
        return self._fetchall(sql, params)

    def get_balance_report(self, start_year, start_month, num_months):
        result = []
        y, m = start_year, start_month
        for _ in range(num_months):
            s = self.get_monthly_summary(y, m)
            s['year'] = y
            s['month'] = m
            result.append(s)
            m += 1
            if m > 12:
                m = 1
                y += 1
        return result

    # ------------------------------------------------------------------
    # AUDIT LOG
    # ------------------------------------------------------------------
    def log_audit(self, table_name, record_id, action, field_name=None,
                  old_value=None, new_value=None):
        """Compatibilidad: inserta una fila en audit_log."""
        self._execute(
            '''INSERT INTO audit_log
               (table_name, record_id, action, field_name, old_value, new_value, user_name)
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (table_name, record_id, action, field_name,
             old_value, new_value, self._get_current_user())
        )

    def get_audit_log(self, limit=200):
        return self._fetchall(
            'SELECT * FROM audit_log ORDER BY changed_at DESC LIMIT ?', (limit,)
        )

    _AUDIT_TABLES = {
        'income_records':   'Ingresos',
        'expense_records':  'Gastos',
        'debts':            'Deudas',
        'app_settings':     'Configuración',
    }

    def get_audit_report(self, year=None, month=None, table_filter=None,
                         action_filter=None, limit=50, offset=0):
        """Retorna (rows, total) para el reporte de auditoría con paginación."""
        conditions = ['1=1']
        params = []

        if year:
            conditions.append("strftime('%Y', changed_at) = ?")
            params.append(str(year))
        if month:
            conditions.append("strftime('%m', changed_at) = ?")
            params.append(f'{int(month):02d}')
        if table_filter:
            conditions.append('table_name = ?')
            params.append(table_filter)
        if action_filter:
            conditions.append('action = ?')
            params.append(action_filter)

        where = ' AND '.join(conditions)
        total_row = self._fetchone(
            f'SELECT COUNT(*) AS n FROM audit_log WHERE {where}', params
        )
        total = total_row['n'] if total_row else 0

        rows = self._fetchall(
            f'SELECT * FROM audit_log WHERE {where} '
            f'ORDER BY changed_at DESC LIMIT ? OFFSET ?',
            params + [limit, offset]
        )
        return rows, total

    # ------------------------------------------------------------------
    # BACKUP / RESTORE
    # ------------------------------------------------------------------
    def export_db(self, dest_path):
        import shutil
        shutil.copy2(self.db_path, dest_path)

    def import_db(self, src_path):
        import shutil
        shutil.copy2(src_path, self.db_path)
        self._init_schema()
