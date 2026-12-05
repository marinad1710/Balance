"""Вкладка бюджета: ввод лимита, таблица и индикаторы."""
import sqlite3
import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox
import database
from logic import parse_amount, format_money

MONTHS = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
          'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь']


def create_budget_tab(tabs, db_path, user_id):
    tab = ttk.Frame(tabs, padding=16)
    tabs.add(tab, text='Бюджет')
    today = date.today()
    month = tk.StringVar(value=MONTHS[today.month - 1])
    year = tk.StringVar(value=str(today.year))
    category = tk.StringVar()
    limit = tk.StringVar()
    category_ids = {}
    form = ttk.LabelFrame(tab, text='Планирование бюджета', padding=12)
    form.pack(fill='x', pady=(0, 12))
    for i, label in enumerate(['Месяц', 'Год', 'Категория', 'Лимит, ₽']):
        ttk.Label(form, text=label).grid(row=0, column=i, sticky='w', padx=4)
    month_input = ttk.Combobox(form, textvariable=month, values=MONTHS, state='readonly', width=14)
    month_input.grid(row=1, column=0, padx=4)
    ttk.Entry(form, textvariable=year, width=8).grid(row=1, column=1, padx=4)
    category_input = ttk.Combobox(form, textvariable=category, state='readonly', width=18)
    category_input.grid(row=1, column=2, padx=4)
    ttk.Entry(form, textvariable=limit, width=14).grid(row=1, column=3, padx=4)
    table_frame = ttk.Frame(tab)
    table_frame.pack(fill='x')
    table = ttk.Treeview(table_frame, columns=('category', 'limit', 'spent', 'left'), show='headings', height=5)
    for key, label in [('category', 'Категория'), ('limit', 'Лимит'), ('spent', 'Потрачено'), ('left', 'Остаток')]:
        table.heading(key, text=label)
        table.column(key, width=160)
    table_scroll = ttk.Scrollbar(table_frame, orient='vertical', command=table.yview)
    table.configure(yscrollcommand=table_scroll.set)
    table_scroll.pack(side='right', fill='y')
    table.pack(side='left', fill='x', expand=True)
    displayed_period = None
    actions = ttk.Frame(tab)
    actions.pack(fill='x', pady=(6, 0))
    status = tk.StringVar()
    ttk.Label(tab, textvariable=status, wraplength=850).pack(anchor='w', pady=4)
    # Прокручиваемые индикаторы: число категорий не ограничено высотой окна.
    area = ttk.Frame(tab)
    area.pack(fill='both', expand=True, pady=10)
    canvas = tk.Canvas(area, height=180, highlightthickness=0, background='#f4f5f7')
    scroll = ttk.Scrollbar(area, orient='vertical', command=canvas.yview)
    canvas.configure(yscrollcommand=scroll.set)
    scroll.pack(side='right', fill='y')
    canvas.pack(side='left', fill='both', expand=True)

    def period():
        if not year.get().isascii() or not year.get().isdigit() or len(year.get()) != 4 or int(year.get()) == 0:
            raise ValueError('Введите год четырьмя цифрами, например 2026.')
        return f'{int(year.get()):04d}-{MONTHS.index(month.get()) + 1:02d}'

    def refresh():
        nonlocal displayed_period
        displayed_period = None
        category_ids.clear()
        for category_id, name in database.get_categories(db_path, user_id=user_id):
            category_ids[name] = category_id
        category_input['values'] = list(category_ids)
        if category.get() not in category_ids:
            category.set(next(iter(category_ids), ''))
        for item in table.get_children():
            table.delete(item)
        canvas.delete('all')
        try:
            selected_period = period()
            rows = database.get_budgets(selected_period, db_path, user_id=user_id)
            displayed_period = selected_period
        except ValueError as error:
            status.set(str(error))
            return
        for i, (name, maximum, spent) in enumerate(rows):
            table.insert('', 'end', values=(name, format_money(maximum), format_money(spent), format_money(maximum - spent)))
            percent = min(100, spent / maximum * 100) if maximum else 100
            color = '#b85f59' if spent >= maximum else '#7393b5'
            y = 12 + i * 58
            canvas.create_text(8, y, text=name, anchor='nw')
            canvas.create_rectangle(200, y, 600, y + 16, fill='#e1e5eb', outline='')
            canvas.create_rectangle(200, y, 200 + 4 * percent, y + 16, fill=color, outline='')
            if spent > maximum:
                warning = 'Лимит превышен на ' + format_money(spent - maximum)
            elif spent == maximum:
                warning = 'Лимит достигнут'
            else:
                warning = 'Осталось ' + format_money(maximum - spent)
            canvas.create_text(200, y + 20, text=warning, anchor='nw', fill=color)
        canvas.configure(scrollregion=(0, 0, 640, max(180, 58 * len(rows))))
        status.set('Лимиты за ' + period() if rows else 'На выбранный месяц лимиты не установлены.')

    def save():
        try:
            selected = category_ids.get(category.get())
            if selected is None:
                raise ValueError('Выберите категорию.')
            database.save_budget(selected, period(), parse_amount(limit.get(), allow_zero=True), db_path, user_id=user_id)
            refresh()
            status.set('Лимит сохранён. Остаток пересчитан.')
        except (ValueError, sqlite3.Error) as error:
            messagebox.showerror('Бюджет', str(error), parent=tab)

    def delete():
        try:
            if period() != displayed_period:
                raise ValueError('Сначала нажмите «Показать».')
            selection = table.selection()
            if not selection:
                raise ValueError('Выберите лимит в таблице.')

            name = table.item(selection[0], 'values')[0]
            category_id = category_ids[name]

            if not messagebox.askyesno(
                'Удаление лимита',
                f'Удалить лимит категории «{name}»?',
                parent=tab
            ):
                return

            database.delete_budget(
                category_id, displayed_period,
                db_path, user_id=user_id
            )
            refresh()
            status.set('Лимит удалён. Расходы сохранены.')
        except (ValueError, sqlite3.Error) as error:
            messagebox.showerror('Бюджет', str(error), parent=tab)

    ttk.Button(actions, text='Удалить лимит', command=delete).pack(side='left')

    ttk.Button(form, text='Сохранить', command=save).grid(row=1, column=4, padx=4)
    ttk.Button(form, text='Показать', command=refresh).grid(row=1, column=5, padx=4)
    month_input.bind('<<ComboboxSelected>>', lambda event: refresh())
    refresh()
    return refresh
