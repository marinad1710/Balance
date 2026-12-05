import sqlite3
import hashlib
import secrets
import hmac
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / 'balans.db'
SCHEMA_PATH = Path(__file__).resolve().parent / 'schema.sql'
DEFAULT_CATEGORIES = ["Питание", "Транспорт", "Учёба", "Развлечения", "Другое"]


def connect(db_path=DB_PATH):
    connection = sqlite3.connect(db_path)
    connection.execute('PRAGMA foreign_keys = ON')
    return connection


def init_database(db_path=DB_PATH):
    with closing(connect(db_path)) as connection:
        connection.executescript(SCHEMA_PATH.read_text(encoding='utf-8'))
        connection.commit()


def hash_password(password, salt):
    # Соль делает хеши одинаковых паролей различными.
    return hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 600000).hex()


def register(login, password, repeated, db_path=DB_PATH):
    login = login.strip()
    if not login or not password or not repeated:
        raise ValueError('Заполните все поля.')
    if len(password) < 5:
        raise ValueError('Пароль должен содержать минимум 5 символов.')
    if password != repeated:
        raise ValueError('Пароли не совпадают.')
    salt = secrets.token_bytes(16)
    password_hash = salt.hex() + ':' + hash_password(password, salt)
    with closing(connect(db_path)) as connection:
        try:
            cursor = connection.execute(
                'INSERT INTO users (login, password_hash) VALUES (?, ?)',
                (login, password_hash)
            )
        except sqlite3.IntegrityError:
            raise ValueError('Такой логин уже существует.') from None
        user_id = cursor.lastrowid
        for name in DEFAULT_CATEGORIES:
            connection.execute('INSERT INTO categories (user_id, name) VALUES (?, ?)',
                               (user_id, name))
        connection.commit()
        return user_id


def authenticate(login, password, db_path=DB_PATH):
    with closing(connect(db_path)) as connection:
        row = connection.execute('SELECT id, password_hash FROM users WHERE login = ?',
                                 (login.strip(),)).fetchone()
    if row is not None:
        salt, stored_hash = row[1].split(':')
        if hmac.compare_digest(stored_hash, hash_password(password, bytes.fromhex(salt))):
            return row[0]
    raise ValueError('Неверный логин или пароль.')


def get_categories(db_path=DB_PATH, *, user_id):
    with closing(connect(db_path)) as connection:
        return connection.execute(
            'SELECT id, name FROM categories WHERE user_id = ? ORDER BY id',
            (user_id,)
        ).fetchall()


def add_expense(category_id, amount, expense_date, comment, db_path=DB_PATH, *, user_id):
    """Проверку текста выполняет logic.py. В запрос передаём готовые значения."""
    with closing(connect(db_path)) as connection:
        category = connection.execute(
            'SELECT id FROM categories WHERE id = ? AND user_id = ?',
            (category_id, user_id)
        ).fetchone()
        if category is None:
            raise ValueError('Выберите категорию пользователя.')
        connection.execute(
            '''INSERT INTO expenses (category_id, amount_kopecks, expense_date, comment)
               VALUES (?, ?, ?, ?)''',
            (category_id, amount, expense_date, comment)
        )
        connection.commit()


def get_expenses(category_id=None, db_path=DB_PATH, *, user_id):
    with closing(connect(db_path)) as connection:
        query = '''SELECT e.id, e.expense_date, c.name, e.amount_kopecks, e.comment
                   FROM expenses AS e JOIN categories AS c ON e.category_id = c.id
                   WHERE c.user_id = ?'''
        values = [user_id]
        if category_id is not None:
            query += ' AND c.id = ?'
            values.append(category_id)
        query += ' ORDER BY e.expense_date DESC, e.id DESC'
        return connection.execute(query, values).fetchall()


def update_expense(expense_id, category_id, amount, expense_date, comment, db_path=DB_PATH, *, user_id):
    """Изменить только существующий расход пользователя."""
    with closing(connect(db_path)) as connection:
        allowed = connection.execute(
            'SELECT id FROM categories WHERE id = ? AND user_id = ?',
            (category_id, user_id)
        ).fetchone()
        if allowed is None:
            raise ValueError('Категория недоступна.')
        cursor = connection.execute(
            '''UPDATE expenses SET category_id = ?, amount_kopecks = ?,
               expense_date = ?, comment = ? WHERE id = ? AND category_id IN
               (SELECT id FROM categories WHERE user_id = ?)''',
            (category_id, amount, expense_date, comment, expense_id, user_id)
        )
        if cursor.rowcount != 1:
            raise ValueError('Расход не найден. Обновите список.')
        connection.commit()


def delete_expense(expense_id, db_path=DB_PATH, *, user_id):
    """Удалить одну запись; подтверждение спрашивает интерфейс."""
    with closing(connect(db_path)) as connection:
        cursor = connection.execute(
            '''DELETE FROM expenses WHERE id = ? AND category_id IN
               (SELECT id FROM categories WHERE user_id = ?)''',
            (expense_id, user_id)
        )
        if cursor.rowcount != 1:
            raise ValueError('Расход не найден.')
        connection.commit()


def save_category(name, category_id=None, db_path=DB_PATH, *, user_id):
    """Без ID создаём категорию, с ID переименовываем существующую."""
    name = name.strip()
    if not name or len(name) > 40:
        raise ValueError('Название должно содержать от 1 до 40 символов.')
    with closing(connect(db_path)) as connection:
        rows = connection.execute(
            'SELECT id, name FROM categories WHERE user_id = ?', (user_id,)
        ).fetchall()
        for existing_id, existing_name in rows:
            if existing_id != category_id and existing_name.casefold() == name.casefold():
                raise ValueError('Такая категория уже существует.')
        if category_id is None:
            connection.execute(
                'INSERT INTO categories (user_id, name) VALUES (?, ?)',
                (user_id, name)
            )
        else:
            cursor = connection.execute(
                'UPDATE categories SET name = ? WHERE id = ? AND user_id = ?',
                (name, category_id, user_id)
            )
            if cursor.rowcount != 1:
                raise ValueError('Категория не найдена.')
        connection.commit()


def delete_category(category_id, db_path=DB_PATH, *, user_id):
    """Внешние ключи запрещают удалять категории с расходами или лимитами."""
    with closing(connect(db_path)) as connection:
        try:
            cursor = connection.execute(
                'DELETE FROM categories WHERE id = ? AND user_id = ?',
                (category_id, user_id)
            )
        except sqlite3.IntegrityError:
            raise ValueError('Категория используется в расходах или бюджетах. Удаление невозможно.') from None
        if cursor.rowcount != 1:
            raise ValueError('Категория не найдена.')
        connection.commit()


def save_budget(category_id, period, limit, db_path=DB_PATH, *, user_id):
    """Один лимит на категорию и месяц; повторное сохранение обновляет его."""
    with closing(connect(db_path)) as connection:
        category = connection.execute('SELECT id FROM categories WHERE id = ? AND user_id = ?',
                                      (category_id, user_id)).fetchone()
        if category is None:
            raise ValueError('Категория недоступна.')
        connection.execute(
            """INSERT INTO budgets (category_id, year_month, limit_kopecks)
               VALUES (?, ?, ?)
               ON CONFLICT(category_id, year_month)
               DO UPDATE SET limit_kopecks = excluded.limit_kopecks""",
            (category_id, period, limit)
        )
        connection.commit()


def delete_budget(category_id, period, db_path=DB_PATH, *, user_id):
    with closing(connect(db_path)) as connection:
        cursor = connection.execute(
            """DELETE FROM budgets WHERE category_id = ? AND year_month = ?
               AND category_id IN (SELECT id FROM categories WHERE user_id = ?)""",
            (category_id, period, user_id)
        )
        if cursor.rowcount != 1:
            raise ValueError('Лимит не найден.')
        connection.commit()


def get_budgets(period, db_path=DB_PATH, *, user_id):
    # LEFT JOIN сохраняет лимит в списке, даже когда расходов ещё нет.
    with closing(connect(db_path)) as connection:
        return connection.execute(
            """SELECT c.name, b.limit_kopecks, COALESCE(SUM(e.amount_kopecks), 0)
               FROM budgets AS b JOIN categories AS c ON b.category_id = c.id
               LEFT JOIN expenses AS e ON e.category_id = c.id
                   AND substr(e.expense_date, 1, 7) = b.year_month
               WHERE c.user_id = ? AND b.year_month = ?
               GROUP BY b.id, c.name, b.limit_kopecks ORDER BY c.name""",
            (user_id, period)
        ).fetchall()


def get_analytics(start, end, db_path=DB_PATH, *, user_id):
    with closing(connect(db_path)) as connection:
        return connection.execute(
            """SELECT c.name, SUM(e.amount_kopecks) AS total
               FROM expenses AS e JOIN categories AS c ON e.category_id = c.id
               WHERE c.user_id = ? AND e.expense_date BETWEEN ? AND ?
               GROUP BY c.id, c.name ORDER BY total DESC, c.name""",
            (user_id, start, end)
        ).fetchall()
