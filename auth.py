"""Один экран входа или регистрации. После входа передаём ID пользователя."""
import sqlite3
import tkinter as tk
from tkinter import ttk
import database


def show_auth(root, db_path, on_login):
    for child in root.winfo_children():
        child.destroy()
    page = ttk.Frame(root, padding=30)
    page.pack(fill='both', expand=True)
    ttk.Label(page, text='Баланс', style='Title.TLabel').pack(anchor='w')
    form = ttk.LabelFrame(page, padding=24)
    form.pack(pady=35)

    def show_form(registration=False, notice=''):
        for child in form.winfo_children():
            child.destroy()
        form.configure(text='Регистрация' if registration else 'Вход')
        login = tk.StringVar()
        password = tk.StringVar()
        repeated = tk.StringVar()
        status = tk.StringVar(value=notice)
        fields = [('Логин', login, ''), ('Пароль', password, '*')]
        if registration:
            fields.append(('Повтор пароля', repeated, '*'))
        for label, variable, mask in fields:
            ttk.Label(form, text=label).pack(anchor='w', pady=(8, 2))
            entry = ttk.Entry(form, textvariable=variable, show=mask, width=35)
            entry.pack(fill='x')

        def submit():
            try:
                if registration:
                    database.register(login.get(), password.get(), repeated.get(), db_path)
                    show_form(False, 'Регистрация успешна. Теперь войдите.')
                else:
                    user_id = database.authenticate(login.get(), password.get(), db_path)
                    on_login(user_id, login.get().strip())
            except (ValueError, sqlite3.Error) as error:
                status.set(str(error))

        ttk.Button(form, text='Зарегистрироваться' if registration else 'Войти',
                   command=submit).pack(fill='x', pady=12)
        ttk.Label(form, textvariable=status, wraplength=320, foreground='#a33b35').pack()
        ttk.Button(form, text='Уже есть учётная запись? Войти' if registration else
                   'Нет учётной записи? Зарегистрироваться',
                   command=lambda: show_form(not registration)).pack(fill='x', pady=6)

    show_form()
