"""Автоматические проверки на временной базе: python -m unittest -v."""
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from datetime import date
import database as db
from logic import parse_amount, parse_date, format_money, calculate_budget, calculate_analytics


class BalanceTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / 'test.db'
        db.init_database(self.path)
        self.user = db.register('test', 'password', 'password', self.path)
        self.other = db.register('other', 'password', 'password', self.path)
        self.category = db.get_categories(self.path, user_id=self.user)[0][0]
        self.today = date.today().isoformat()

    def test_auth(self):
        self.assertEqual(db.authenticate('test', 'password', self.path), self.user)
        for login, password, repeated in [('test', 'a', 'a'), ('', 'a', 'a'), ('new', 'a', 'b')]:
            with self.assertRaises(ValueError):
                db.register(login, password, repeated, self.path)
        with self.assertRaises(ValueError):
            db.authenticate('test', 'wrong', self.path)
        with closing(db.connect(self.path)) as connection:
            hashes = connection.execute('SELECT password_hash FROM users').fetchall()
        self.assertNotEqual(hashes[0], hashes[1])

    def test_amount_date(self):
        self.assertEqual(parse_amount(' 450,50 '), 45050)
        self.assertEqual(parse_amount('0', allow_zero=True), 0)
        for text in ['0', '-1', '', '1.234', 'abc']:
            with self.assertRaises(ValueError):
                parse_amount(text)
        with self.assertRaises(ValueError):
            parse_date('31.02.2026')
        self.assertEqual(format_money(-250), '−2,50 ₽')

    def test_expenses_and_isolation(self):
        db.add_expense(self.category, 320000, self.today, 'Проезд', self.path, user_id=self.user)
        rows = db.get_expenses(self.category, self.path, user_id=self.user)
        expense = rows[0][0]
        self.assertEqual(rows[0][3], 320000)
        self.assertEqual(db.get_expenses(db_path=self.path, user_id=self.other), [])
        for operation, args in [(db.delete_expense, (expense,)),
                                (db.add_expense, (self.category, 100, self.today, '')),
                                (db.update_expense, (expense, self.category, 100, self.today, '')),
                                (db.save_budget, (self.category, self.today[:7], 100)),
                                (db.delete_category, (self.category,))]:
            with self.assertRaises(ValueError):
                operation(*args, self.path, user_id=self.other)
        db.update_expense(expense, self.category, 100, self.today, 'Новый', self.path, user_id=self.user)
        self.assertEqual(db.get_expenses(db_path=self.path, user_id=self.user)[0][3], 100)
        db.delete_expense(expense, self.path, user_id=self.user)
        self.assertEqual(db.get_expenses(db_path=self.path, user_id=self.user), [])

    def test_budget_and_analytics(self):
        period = self.today[:7]
        db.save_budget(self.category, period, 300000, self.path, user_id=self.user)
        self.assertEqual(db.get_budgets(period, self.path, user_id=self.user)[0][2], 0)
        db.add_expense(self.category, 320000, self.today, '', self.path, user_id=self.user)
        self.assertEqual(db.get_budgets(period, self.path, user_id=self.user)[0][1:], (300000, 320000))
        db.save_budget(self.category, period, 320000, self.path, user_id=self.user)
        self.assertEqual(len(db.get_budgets(period, self.path, user_id=self.user)), 1)
        self.assertEqual(db.get_budgets(period, self.path, user_id=self.user)[0][1:], (320000, 320000))
        self.assertEqual(db.get_budgets('1900-01', self.path, user_id=self.user), [])
        self.assertEqual(db.get_budgets(period, self.path, user_id=self.other), [])
        self.assertEqual(db.get_analytics(self.today, self.today, self.path, user_id=self.user)[0][1], 320000)
        self.assertEqual(db.get_analytics('1900-01-01', '1900-01-31', self.path, user_id=self.user), [])
        self.assertEqual(db.get_analytics(self.today, self.today, self.path, user_id=self.other), [])
        with self.assertRaises(ValueError):
            db.delete_category(self.category, self.path, user_id=self.user)

    def test_categories(self):
        db.save_category('Новая', db_path=self.path, user_id=self.user)
        category = db.get_categories(self.path, user_id=self.user)[-1][0]
        with self.assertRaises(ValueError):
            db.save_category('новая', db_path=self.path, user_id=self.user)
        db.save_category('Другое имя', category, self.path, user_id=self.user)
        db.delete_category(category, self.path, user_id=self.user)


    def test_calculate_budget(self):
        remaining, percent, reached, warning = calculate_budget(300000, 100000)
        self.assertEqual(remaining, 200000)
        self.assertAlmostEqual(percent, 100 / 3)
        self.assertFalse(reached)
        self.assertEqual(warning, 'Осталось 2 000,00 ₽')

        self.assertEqual(
            calculate_budget(300000, 300000),
            (0, 100, True, 'Лимит достигнут')
        )
        self.assertEqual(
            calculate_budget(300000, 320000),
            (-20000, 100, True, 'Лимит превышен на 200,00 ₽')
        )

    def test_calculate_analytics(self):
        rows = [('Питание', 60000), ('Транспорт', 40000)]
        total, shares, top = calculate_analytics(rows)
        self.assertEqual(total, 100000)
        self.assertEqual(shares, [
            ('Питание', 60000, 60.0),
            ('Транспорт', 40000, 40.0)
        ])
        self.assertEqual(top, ('Питание', 60000))
        self.assertEqual(calculate_analytics([]), (0, [], None))

    def test_delete_budget(self):
        period = self.today[:7]
        db.save_budget(self.category, period, 300000, self.path, user_id=self.user)
        db.add_expense(self.category, 100000, self.today, '', self.path, user_id=self.user)

        with self.assertRaises(ValueError):
            db.delete_budget(self.category, period, self.path, user_id=self.other)

        db.delete_budget(self.category, period, self.path, user_id=self.user)
        self.assertEqual(db.get_budgets(period, self.path, user_id=self.user), [])
        self.assertEqual(db.get_expenses(db_path=self.path, user_id=self.user)[0][3], 100000)


if __name__ == '__main__':
    unittest.main()
