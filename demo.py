"""Демонстрационная база отдельно от рабочей. Логин student, пароль demo123."""
from datetime import date
from pathlib import Path
import database
from main import build_app


def prepare_demo(demo_path):
    database.init_database(demo_path)
    try:
        database.authenticate('student', 'demo123', demo_path)
    except ValueError:
        user_id = database.register('student', 'demo123', 'demo123', demo_path)
        categories = {name: category_id for category_id, name in
                      database.get_categories(demo_path, user_id=user_id)}
        today = date.today().isoformat()
        for name, amount, comment in [('Питание', 850000, 'Продукты'),
                                      ('Транспорт', 320000, 'Проездной'),
                                      ('Развлечения', 150000, 'Кино')]:
            database.add_expense(categories[name], amount, today, comment, demo_path, user_id=user_id)
        for name, limit in [('Питание', 1200000), ('Транспорт', 300000), ('Развлечения', 500000)]:
            database.save_budget(categories[name], today[:7], limit, demo_path, user_id=user_id)


if __name__ == '__main__':
    demo_path = Path(__file__).resolve().parent / 'balans_demo.db'
    prepare_demo(demo_path)
    print('Демонстрационный вход: student / demo123')
    window = build_app(demo_path)
    window.title('Баланс — демонстрационная база')
    window.mainloop()
