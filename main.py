"""Запуск: python main.py. Приложение «Баланс»."""

import sqlite3
import tkinter as tk
from datetime import date
from tkinter import messagebox, simpledialog, ttk

import database
from help_page import create_help_tab
from auth import show_auth
from budget_page import create_budget_tab
from analytics_page import create_analytics_tab
from logic import format_money, parse_amount, parse_date


def build_app(db_path=database.DB_PATH):
    database.init_database(db_path)
    root = tk.Tk()
    root.title('Баланс — учёт расходов')
    root.geometry('1060x760')
    root.minsize(980, 740)
    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure('.', font=('Arial', 11), background='#f6f7f9', foreground='#252a30')
    style.configure('TButton', background='#e4e9ef')
    style.configure('TNotebook.Tab', padding=(12, 8), background='#e4e9ef')
    style.map('TNotebook.Tab', background=[('selected', '#cddbeb')])
    style.configure('Treeview', background='white', fieldbackground='white')
    root.configure(background='#f6f7f9')
    style.configure('TButton', padding=8)
    style.configure('Treeview', rowheight=30)
    style.configure('Treeview.Heading', font=('Arial', 10, 'bold'))
    style.configure('Title.TLabel', font=('Arial', 23, 'bold'))
    style.configure('Total.TLabel', font=('Arial', 15, 'bold'))

    def login(user_id, login_name):
        show_main(root, db_path, user_id, login_name, logout)

    def logout():
        show_auth(root, db_path, login)

    logout()
    return root


def show_main(root, db_path, user_id, login_name, logout):
    for child in root.winfo_children():
        child.destroy()
    categories = database.get_categories(db_path, user_id=user_id)
    category_ids = {name: category_id for category_id, name in categories}

    page = ttk.Frame(root, padding=20)
    page.pack(fill='both', expand=True)
    ttk.Label(page, text='Баланс', style='Title.TLabel').pack(anchor='w')
    header = ttk.Frame(page)
    header.pack(fill='x', pady=(4, 16))
    ttk.Label(header, text='Пользователь: ' + login_name).pack(side='left')
    ttk.Button(header, text='Выйти', command=logout).pack(side='right')

    tabs = ttk.Notebook(page)
    tabs.pack(fill='both', expand=True)
    expenses_tab = ttk.Frame(tabs, padding=16)
    tabs.add(expenses_tab, text='Расходы')

    refresh_budget = create_budget_tab(tabs, db_path, user_id)
    refresh_analytics = create_analytics_tab(tabs, db_path, user_id)

    categories_tab = ttk.Frame(tabs, padding=16)
    tabs.add(categories_tab, text='Категории')

    # Добавляем вкладку с инструкцией по работе с программой.
    create_help_tab(tabs)

    amount_var = tk.StringVar()
    category_var = tk.StringVar(value=categories[0][1] if categories else '')
    date_var = tk.StringVar(value=date.today().strftime('%d.%m.%Y'))
    comment_var = tk.StringVar()
    filter_var = tk.StringVar(value='Все категории')
    total_var = tk.StringVar()
    status_var = tk.StringVar(value='Добавьте первый расход. Данные сохраняются после закрытия окна.')

    form = ttk.LabelFrame(expenses_tab, text='Новый расход', padding=12)
    form.pack(fill='x', pady=(0, 20))
    for column in range(4):
        form.columnconfigure(column, weight=1)
    for column, label in enumerate(['Сумма, ₽', 'Категория', 'Дата, ДД.ММ.ГГГГ', 'Комментарий']):
        ttk.Label(form, text=label).grid(row=0, column=column, sticky='w', padx=5, pady=5)
    amount_entry = ttk.Entry(form, textvariable=amount_var, width=16)
    amount_entry.grid(row=1, column=0, sticky='ew', padx=5)
    category_input = ttk.Combobox(form, textvariable=category_var, values=list(category_ids), state='readonly', width=18)
    category_input.grid(row=1, column=1, sticky='ew', padx=5)
    ttk.Entry(form, textvariable=date_var, width=17).grid(row=1, column=2, sticky='ew', padx=5)
    ttk.Entry(form, textvariable=comment_var, width=24).grid(row=1, column=3, sticky='ew', padx=5)

    toolbar = ttk.Frame(expenses_tab)
    toolbar.pack(fill='x', pady=(0, 12))
    ttk.Label(toolbar, text='История расходов', style='Total.TLabel').pack(side='left')
    category_filter = ttk.Combobox(toolbar, textvariable=filter_var, values=['Все категории'] + list(category_ids), state='readonly', width=22)
    category_filter.pack(side='right')

    table_frame = ttk.Frame(expenses_tab)
    table_frame.pack(fill='both', expand=True)
    table = ttk.Treeview(table_frame, columns=('date', 'category', 'amount', 'comment'), show='headings', height=5)
    for key, label, width in [('date', 'Дата', 120), ('category', 'Категория', 180), ('amount', 'Сумма', 150), ('comment', 'Комментарий', 420)]:
        table.heading(key, text=label)
        table.column(key, width=width, anchor='e' if key == 'amount' else 'w')
    scrollbar = ttk.Scrollbar(table_frame, orient='vertical', command=table.yview)
    table.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side='right', fill='y')
    table.pack(side='left', fill='both', expand=True)
    ttk.Label(expenses_tab, textvariable=total_var, style='Total.TLabel').pack(anchor='e', pady=(16, 8))
    ttk.Label(expenses_tab, textvariable=status_var, wraplength=880).pack(anchor='w')

    def refresh_table(event=None):
        selected_category = category_ids.get(filter_var.get())
        rows = database.get_expenses(selected_category, db_path, user_id=user_id)
        for item in table.get_children():
            table.delete(item)
        total = 0
        for expense_id, expense_date, category, amount, comment in rows:
            shown_date = date.fromisoformat(expense_date).strftime('%d.%m.%Y')
            table.insert('', 'end', iid=str(expense_id), values=(shown_date, category, format_money(amount), comment))
            total += amount
        total_var.set('Итого по списку: ' + format_money(total))
        refresh_budget()
        refresh_analytics()

    def clear_form():
        amount_var.set('')
        comment_var.set('')
        date_var.set(date.today().strftime('%d.%m.%Y'))
        category_var.set(next(iter(category_ids), ''))
        amount_entry.focus_set()

    def save_expense():
        try:
            amount = parse_amount(amount_var.get())
            expense_date = parse_date(date_var.get())
            category_id = category_ids.get(category_var.get())
            if category_id is None:
                raise ValueError('Сначала создайте и выберите категорию.')
            database.add_expense(category_id, amount, expense_date, comment_var.get().strip(), db_path, user_id=user_id)
        except ValueError as error:
            messagebox.showerror('Проверьте данные', str(error), parent=root)
            return
        except sqlite3.Error:
            messagebox.showerror('Ошибка сохранения', 'Не удалось сохранить расход. Проверьте доступ к папке приложения.', parent=root)
            return
        # Сбрасываем фильтр, чтобы новая запись обязательно была видна.
        filter_var.set('Все категории')
        refresh_table()
        clear_form()
        status_var.set('Расход успешно добавлен. Список и итог обновлены.')
        # Предупреждаем о лимите месяца именно сохранённого расхода.
        warn_budget(expense_date, category_id)

    def warn_budget(expense_date, category_id):
        for name, maximum, spent in database.get_budgets(expense_date[:7], db_path, user_id=user_id):
            if category_ids.get(name) == category_id and spent >= maximum:
                warning = 'Лимит достигнут' if spent == maximum else 'Лимит превышен на ' + format_money(spent - maximum)
                messagebox.showwarning('Бюджет', name + ': ' + warning, parent=root)

    ttk.Button(form, text='Добавить расход', command=save_expense).grid(row=2, column=0, columnspan=2, sticky='w', padx=5, pady=(14, 0))
    ttk.Button(form, text='Очистить форму', command=clear_form).grid(row=2, column=2, columnspan=2, sticky='e', padx=5, pady=(14, 0))
    def edit_selected():
        selected = table.selection()
        if not selected:
            messagebox.showinfo('Выберите запись', 'Сначала нажмите на расход в таблице.', parent=root)
            return
        expense_id = int(selected[0])
        for row in database.get_expenses(db_path=db_path, user_id=user_id):
            if row[0] == expense_id:
                open_edit_dialog(row)
                break

    def open_edit_dialog(row):
        dialog = tk.Toplevel(root)
        dialog.title('Изменение расхода')
        dialog.transient(root)
        dialog.grab_set()
        edit_amount = tk.StringVar(value=f'{row[3] // 100}.{row[3] % 100:02d}')
        edit_category = tk.StringVar(value=row[2])
        edit_date = tk.StringVar(value=date.fromisoformat(row[1]).strftime('%d.%m.%Y'))
        edit_comment = tk.StringVar(value=row[4])
        form_edit = ttk.Frame(dialog, padding=16)
        form_edit.pack(fill='both', expand=True)
        fields = [('Сумма, ₽', edit_amount), ('Категория', edit_category),
                  ('Дата', edit_date), ('Комментарий', edit_comment)]
        for i, (label, variable) in enumerate(fields):
            ttk.Label(form_edit, text=label).grid(row=i, column=0, sticky='w', pady=5)
            if variable == edit_category:
                field = ttk.Combobox(form_edit, textvariable=variable, values=list(category_ids), state='readonly')
            else:
                field = ttk.Entry(form_edit, textvariable=variable)
            field.grid(row=i, column=1, padx=8, pady=5)

        def save_changes():
            try:
                amount = parse_amount(edit_amount.get())
                expense_date = parse_date(edit_date.get())
                database.update_expense(row[0], category_ids[edit_category.get()], amount,
                                        expense_date, edit_comment.get().strip(), db_path, user_id=user_id)
            except (ValueError, sqlite3.Error) as error:
                messagebox.showerror('Проверьте данные', str(error), parent=dialog)
                return
            dialog.destroy()
            refresh_table()
            status_var.set('Расход изменён. Итоги пересчитаны.')
            warn_budget(expense_date, category_ids[edit_category.get()])

        ttk.Button(form_edit, text='Сохранить', command=save_changes).grid(row=4, column=0, pady=10)
        ttk.Button(form_edit, text='Отмена', command=dialog.destroy).grid(row=4, column=1, pady=10)

    def delete_selected():
        selected = table.selection()
        if not selected:
            messagebox.showinfo('Выберите запись', 'Сначала нажмите на расход в таблице.', parent=root)
            return
        if not messagebox.askyesno('Удаление', 'Удалить выбранный расход?', parent=root):
            return
        try:
            database.delete_expense(int(selected[0]), db_path, user_id=user_id)
        except (ValueError, sqlite3.Error) as error:
            messagebox.showerror('Удаление не выполнено', str(error), parent=root)
            return
        refresh_table()
        clear_form()
        status_var.set('Расход удалён. Итог пересчитан.')

    expense_buttons = ttk.Frame(expenses_tab)
    expense_buttons.pack(fill='x', pady=8)
    ttk.Button(expense_buttons, text='Изменить выбранный', command=edit_selected).pack(side='left')
    ttk.Button(expense_buttons, text='Удалить выбранный', command=delete_selected).pack(side='left', padx=8)

    category_form = ttk.Frame(categories_tab)
    category_form.pack(fill='x', pady=(0, 12))
    new_category = tk.StringVar()
    ttk.Label(category_form, text='Название категории').pack(anchor='w')
    ttk.Entry(category_form, textvariable=new_category, width=35).pack(side='left', padx=(0, 10))
    category_table = ttk.Treeview(categories_tab, columns=('name',), show='headings', height=10)
    category_table.heading('name', text='Название категории')
    category_table.pack(fill='both', expand=True, pady=(0, 12))

    def refresh_categories():
        category_ids.clear()
        for item in category_table.get_children():
            category_table.delete(item)
        for category_id, name in database.get_categories(db_path, user_id=user_id):
            category_ids[name] = category_id
            category_table.insert('', 'end', iid=str(category_id), values=(name,))
        category_input['values'] = list(category_ids)
        category_filter['values'] = ['Все категории'] + list(category_ids)
        filter_var.set('Все категории')
        clear_form()
        refresh_table()

    def add_category():
        name = new_category.get()
        try:
            database.save_category(name, db_path=db_path, user_id=user_id)
        except (ValueError, sqlite3.Error) as error:
            messagebox.showerror('Категория не сохранена', str(error), parent=root)
            return
        refresh_categories()
        new_category.set('')
        status_var.set('Категория добавлена. Форма расхода очищена.')

    def rename_category():
        selected = category_table.selection()
        if not selected:
            messagebox.showinfo('Выберите категорию', 'Выберите строку в списке категорий.', parent=root)
            return
        old_name = category_table.item(selected[0], 'values')[0]
        name = simpledialog.askstring('Переименование', 'Новое название:', initialvalue=old_name, parent=root)
        if name is None:
            return
        try:
            database.save_category(name, int(selected[0]), db_path, user_id=user_id)
        except (ValueError, sqlite3.Error) as error:
            messagebox.showerror('Категория не сохранена', str(error), parent=root)
            return
        refresh_categories()
        status_var.set('Категория переименована. Форма расхода очищена.')

    def remove_category():
        selected = category_table.selection()
        if not selected:
            messagebox.showinfo('Выберите категорию', 'Выберите строку в списке категорий.', parent=root)
            return
        if not messagebox.askyesno('Удаление', 'Удалить выбранную категорию?', parent=root):
            return
        try:
            database.delete_category(int(selected[0]), db_path, user_id=user_id)
        except (ValueError, sqlite3.Error) as error:
            messagebox.showerror('Удаление не выполнено', str(error), parent=root)
            return
        refresh_categories()
        status_var.set('Категория удалена. Форма расхода очищена.')

    category_buttons = ttk.Frame(categories_tab)
    category_buttons.pack(fill='x')
    ttk.Button(category_form, text='Добавить категорию', command=add_category).pack(side='left')
    ttk.Button(category_buttons, text='Переименовать', command=rename_category).pack(side='left', padx=8)
    ttk.Button(category_buttons, text='Удалить', command=remove_category).pack(side='left')
    ttk.Label(categories_tab, text='Категорию с расходами или лимитами удалить нельзя.').pack(anchor='w', pady=12)
    refresh_categories()

    def tab_changed(event):
        if tabs.tab(tabs.select(), 'text') == 'Бюджет':
            refresh_budget()
        elif tabs.tab(tabs.select(), 'text') == 'Аналитика':
            refresh_analytics()

    tabs.bind('<<NotebookTabChanged>>', tab_changed)
    category_filter.bind('<<ComboboxSelected>>', refresh_table)
    refresh_table()
    amount_entry.focus_set()
    return root


if __name__ == '__main__':
    try:
        window = build_app()
        window.mainloop()
    except sqlite3.Error as error:
        messagebox.showerror('База данных недоступна', str(error))
