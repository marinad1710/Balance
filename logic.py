"""Небольшие функции для проверки и форматирования данных, без интерфейса и БД."""

from datetime import date, datetime


def parse_amount(text, allow_zero=False):
    """Превратить строку '450,50' в целое число 45050 копеек."""
    text = text.strip().replace(',', '.')
    if not text:
        raise ValueError('Введите сумму расхода или лимит.')
    parts = text.split('.')
    if len(parts) > 2 or not parts[0].isascii() or not parts[0].isdigit():
        raise ValueError('Введите сумму числом, например 450 или 450,50.')

    rubles = parts[0]
    pennies = parts[1] if len(parts) == 2 else ''
    if len(parts) == 2 and (not pennies.isascii() or not pennies.isdigit()):
        raise ValueError('После запятой укажите одну или две цифры.')
    if len(pennies) > 2:
        raise ValueError('У суммы может быть не больше двух знаков после запятой.')
    if len(rubles) > 9:
        raise ValueError('Сумма должна быть меньше 1 000 000 000 рублей.')

    amount = int(rubles) * 100 + int(pennies.ljust(2, '0'))
    if amount == 0 and not allow_zero:
        raise ValueError('Сумма должна быть больше нуля.')
    return amount


def parse_date(text, allow_future=False):
    """Проверить дату ДД.ММ.ГГГГ и вернуть формат ГГГГ-ММ-ДД для БД."""
    text = text.strip()
    try:
        value = datetime.strptime(text, '%d.%m.%Y').date()
    except ValueError:
        raise ValueError('Введите существующую дату в формате ДД.ММ.ГГГГ.') from None
    if value.strftime('%d.%m.%Y') != text:
        raise ValueError('Используйте формат ДД.ММ.ГГГГ, например 05.11.2026.')
    if value > date.today() and not allow_future:
        raise ValueError('Дата расхода не может быть в будущем.')
    return value.isoformat()


def format_money(amount):
    """Превратить 45050 копеек в строку '450,50 ₽'."""
    sign = '−' if amount < 0 else ''
    rubles, pennies = divmod(abs(amount), 100)
    rubles_text = f'{rubles:,}'.replace(',', ' ')
    return f'{sign}{rubles_text},{pennies:02d} ₽'
